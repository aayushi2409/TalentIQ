"""Runs the hybrid matcher for every application of a job and stores explainable results.

Only skills, experience and the SANITIZED resume text are used: names, contact details and
protected attributes never enter scoring.
"""
from sqlalchemy.orm import Session

from app.ml.keyword_matcher import keyword_score
from app.ml.scorer import METHOD_VERSION, DEFAULT_WEIGHTS, combine, experience_score, validate_weights
from app.ml.tfidf_matcher import tfidf_similarities
from app.models import Application, CandidateSkill, Job, MatchResult, Resume, ResumeChunk
from app.models.enums import ProcessingStatus


def job_text(job: Job) -> str:
    return "\n".join([job.title, job.description_text, " ".join(job.required_skills or []), " ".join(job.preferred_skills or [])])


def latest_resume(app: Application) -> Resume | None:
    done = [r for r in app.candidate.resumes if r.processing_status == ProcessingStatus.done and r.sanitized_text]
    return max(done, key=lambda r: r.uploaded_at) if done else None


def resolve_weights(job: Job, override: dict | None) -> dict:
    return validate_weights(override or job.scoring_weights or DEFAULT_WEIGHTS)


def match_job(db: Session, job: Job, weights_override: dict | None = None) -> dict:
    """Score all applications that have a processed resume. Returns a small run summary."""
    weights = resolve_weights(job, weights_override)
    apps = [(a, latest_resume(a)) for a in job.applications]
    ready = [(a, r) for a, r in apps if r is not None]
    skipped = len(apps) - len(ready)
    if not ready:
        return {"scored": 0, "skipped_unprocessed": skipped, "semantic_used": False}

    tf = tfidf_similarities(job_text(job), [r.sanitized_text for _, r in ready])

    semantic: dict[int, float] = {}
    semantic_used = False
    try:
        from app.ml.semantic_matcher import embed, pooled_similarity
        jv = embed([job_text(job)])[0]
        for a, r in ready:
            chunks = [c.text for c in db.query(ResumeChunk).filter(ResumeChunk.resume_id == r.id).order_by(ResumeChunk.chunk_index)]
            if chunks:
                semantic[a.id] = pooled_similarity(jv, embed(chunks))
        semantic_used = True
    except Exception:  # EmbeddingUnavailable or missing package: the scorer redistributes the weight
        semantic = {}

    for (a, r), tf_raw in zip(ready, tf):
        skill_rows = db.query(CandidateSkill).filter(CandidateSkill.candidate_id == a.candidate_id).all()
        have = {s.skill_name for s in skill_rows}
        kw = keyword_score(have, job.required_skills or [], job.preferred_skills or [])
        exp = experience_score(a.candidate.experience_years or 0, job.min_experience_years or 0)
        bd = combine(kw.score, tf_raw, semantic.get(a.id), exp, weights)
        evidence_by_skill = {s.skill_name: s.evidence_snippet for s in skill_rows if s.evidence_snippet}
        matched = kw.matched_required + kw.matched_preferred
        missing = [{"skill": s, "importance": "required"} for s in kw.missing_required] + \
                  [{"skill": s, "importance": "preferred"} for s in kw.missing_preferred]
        notes = list(bd.notes)
        if semantic_used and a.id not in semantic:
            notes.append("No resume chunks were indexed for this candidate, so semantic similarity is missing.")
        db.query(MatchResult).filter(MatchResult.application_id == a.id).delete()
        db.add(MatchResult(
            application_id=a.id, keyword_score=bd.keyword, tfidf_score=bd.tfidf, semantic_score=bd.semantic,
            experience_score=bd.experience, final_score=bd.final, matched_skills=matched, missing_skills=missing,
            evidence=[{"skill": s, "snippet": evidence_by_skill[s]} for s in matched if s in evidence_by_skill][:12],
            weights_used={**bd.weights_used, "_contributions": bd.contributions, "_notes": notes}, method_version=METHOD_VERSION))
    db.commit()
    return {"scored": len(ready), "skipped_unprocessed": skipped, "semantic_used": semantic_used and bool(semantic)}
