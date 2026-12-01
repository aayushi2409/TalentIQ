"""Indexing resume chunks and answering recruiter questions with retrieval + Gemini (RAG)."""
import logging

from sqlalchemy.orm import Session

from app.genai import prompts
from app.genai.gemini_client import GeminiError, GeminiNotConfigured, generate_json
from app.genai.output_schemas import RagAnswer
from app.genai.rag import vector_store
from app.genai.rag.chunker import chunk_text
from app.ml.semantic_matcher import EmbeddingUnavailable, embed
from app.models import Application, Candidate, Resume, ResumeChunk, User
from app.schemas.assistant import AskOut, Citation

log = logging.getLogger(__name__)
MIN_SIMILARITY = 0.25  # below this the retrieved text is treated as unrelated
TOP_SOURCES = 6


def index_resume(db: Session, resume: Resume, text: str) -> str | None:
    """Create chunk rows and add their vectors to FAISS. Returns a warning string if embeddings failed."""
    db.query(ResumeChunk).filter(ResumeChunk.resume_id == resume.id).delete()
    chunks = [ResumeChunk(resume_id=resume.id, candidate_id=resume.candidate_id, chunk_index=i, text=t)
              for i, t in enumerate(chunk_text(text))]
    db.add_all(chunks)
    db.flush()  # assigns ids
    try:
        vectors = embed([c.text for c in chunks])
        vector_store.add([c.id for c in chunks], vectors)
    except EmbeddingUnavailable as exc:
        return f"Semantic search index unavailable: {exc}"
    except Exception as exc:  # faiss missing, disk error...
        log.warning("Vector indexing failed: %s", exc)
        return "Semantic search index could not be updated."
    return None


def rebuild_index(db: Session, user: User) -> int:
    """Re-embed every chunk the user owns (use after installing the embedding model)."""
    rows = db.query(ResumeChunk).join(Candidate, Candidate.id == ResumeChunk.candidate_id) \
        .filter(Candidate.owner_id == user.id).all()
    if not rows:
        return 0
    vectors = embed([r.text for r in rows])
    vector_store.add([r.id for r in rows], vectors)
    return len(rows)


def ask(db: Session, user: User, question: str, job_id: int | None) -> AskOut:
    notes: list[str] = []
    try:
        qvec = embed([question])[0]
        hits = vector_store.search(qvec, 80)
    except EmbeddingUnavailable as exc:
        return AskOut(answer="The assistant needs the embedding model to search resumes, and it is unavailable. "
                             f"({exc})", mode="retrieval_only", insufficient_information=True, citations=[])
    if not hits:
        return AskOut(answer="No resumes are indexed yet. Upload resumes first.", mode="retrieval_only",
                      insufficient_information=True, citations=[])

    scores = dict(hits)
    q = db.query(ResumeChunk, Candidate).join(Candidate, Candidate.id == ResumeChunk.candidate_id) \
        .filter(ResumeChunk.id.in_(scores), Candidate.owner_id == user.id)  # ownership filter: own data only
    if job_id is not None:
        q = q.join(Application, Application.candidate_id == Candidate.id).filter(Application.job_id == job_id)
    rows = sorted(q.all(), key=lambda r: scores[r[0].id], reverse=True)

    picked, per_candidate = [], {}
    for chunk, cand in rows:
        if scores[chunk.id] < MIN_SIMILARITY or per_candidate.get(cand.id, 0) >= 2:
            continue
        per_candidate[cand.id] = per_candidate.get(cand.id, 0) + 1
        picked.append((chunk, cand))
        if len(picked) == TOP_SOURCES:
            break
    if not picked:
        return AskOut(answer="I could not find resume content relevant to that question, so I can't answer it from the data.",
                      mode="retrieval_only", insufficient_information=True, citations=[])

    sources = [{"ref": f"S{i}", "candidate_id": c.id, "text": ch.text} for i, (ch, c) in enumerate(picked, 1)]
    citations = [Citation(ref=s["ref"], candidate_id=c.id, candidate_name=c.full_name or f"Candidate #{c.id}",
                          excerpt=ch.text[:300], similarity=round(scores[ch.id], 3))
                 for s, (ch, c) in zip(sources, picked)]
    try:
        result = generate_json(prompts.SYSTEM_RULES, prompts.rag_prompt(question, sources), RagAnswer)
    except GeminiNotConfigured:
        return AskOut(answer="Gemini is not configured, so here are the most relevant resume passages instead.",
                      mode="retrieval_only", insufficient_information=False, citations=citations,
                      notes=["Set GEMINI_API_KEY to get written answers."])
    except GeminiError as exc:
        return AskOut(answer=f"{exc.user_message} Here are the most relevant passages found.", mode="retrieval_only",
                      insufficient_information=False, citations=citations)

    valid = {s["ref"] for s in sources}
    cited = [r for r in result.cited_sources if r in valid]
    if cited:
        citations = [c for c in citations if c.ref in cited]
    else:
        notes.append("The model cited no valid sources. Treat this answer with caution and check the passages below.")
    return AskOut(answer=result.answer, mode="generated", insufficient_information=result.insufficient_information,
                  citations=citations, notes=notes)
