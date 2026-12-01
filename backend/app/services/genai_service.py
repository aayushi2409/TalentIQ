"""Gemini-powered assistance for one application: summary, skill-gap explanation, interview questions.

Safety flow for every call:
  1. build the context from SANITIZED text only (no name, email, phone)
  2. scan documents for prompt-injection phrases and report them
  3. call Gemini with fixed rules + untrusted-data blocks, requesting JSON
  4. validate with Pydantic, then verify every quote really occurs in the resume
"""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.genai import prompts
from app.genai.gemini_client import GeminiError, generate_json
from app.genai.grounding import filter_grounded, quote_is_grounded
from app.genai.injection_guard import detect
from app.genai.output_schemas import CandidateSummary, InterviewQuestionSet, SkillGapReport
from app.ml.keyword_matcher import keyword_score
from app.models import Application, CandidateSkill
from app.schemas.assistant import AIResult
from app.services.matching_service import latest_resume


def _context(db: Session, app: Application):
    resume = latest_resume(app)
    if resume is None:
        raise HTTPException(409, "This candidate's resume has not been processed successfully yet.")
    skills = [s.skill_name for s in db.query(CandidateSkill).filter(CandidateSkill.candidate_id == app.candidate_id)]
    cand = {"skills": skills, "education": [e["text"] for e in app.candidate.education],
            "experience_years": app.candidate.experience_years, "resume_text": resume.sanitized_text}
    job = app.job
    jd = {"title": job.title, "description_text": job.description_text, "required_skills": job.required_skills,
          "preferred_skills": job.preferred_skills, "min_experience_years": job.min_experience_years}
    flags = sorted(set(resume.injection_flags or []) | set(detect(job.description_text)))
    return cand, jd, flags, resume.sanitized_text


def _run(fn):
    try:
        return fn()
    except GeminiError as exc:
        raise HTTPException(exc.status_code, exc.user_message)


def summarize(db: Session, app: Application) -> AIResult:
    cand, jd, flags, source = _context(db, app)
    out = _run(lambda: generate_json(prompts.SYSTEM_RULES, prompts.summary_prompt(cand, jd), CandidateSummary))
    strengths, removed_s = filter_grounded(out.strengths, source)
    concerns, removed_c = filter_grounded(out.concerns, source, require_quote=False)  # a concern may be an absence
    data = out.model_copy(update={"strengths": strengths, "concerns": concerns}).model_dump()
    return AIResult(data=data, injection_flags=flags, unverified_removed=removed_s + removed_c)


def _missing(db: Session, app: Application, jd: dict):
    have = {s.skill_name for s in db.query(CandidateSkill).filter(CandidateSkill.candidate_id == app.candidate_id)}
    kw = keyword_score(have, jd["required_skills"] or [], jd["preferred_skills"] or [])
    return sorted(have), kw


def skill_gap(db: Session, app: Application) -> AIResult:
    cand, jd, flags, source = _context(db, app)
    matched, kw = _missing(db, app, jd)
    missing = {"required": kw.missing_required, "preferred": kw.missing_preferred}
    if not (kw.missing_required or kw.missing_preferred):
        return AIResult(data={"overall": "No listed skills are missing from this resume.", "gaps": []}, injection_flags=flags)
    out = _run(lambda: generate_json(prompts.SYSTEM_RULES, prompts.skill_gap_prompt(cand, jd, matched, missing), SkillGapReport))
    allowed = set(kw.missing_required + kw.missing_preferred)
    gaps, removed = [], 0
    for g in out.gaps:
        if g.skill.lower() not in allowed:  # the engine decides what is missing, not the LLM
            removed += 1
            continue
        if g.related_quote and not quote_is_grounded(g.related_quote, source):
            g = g.model_copy(update={"related_quote": None}); removed += 1
        gaps.append(g)
    return AIResult(data=out.model_copy(update={"gaps": gaps}).model_dump(), injection_flags=flags, unverified_removed=removed)


def interview_questions(db: Session, app: Application, count: int = 8) -> AIResult:
    cand, jd, flags, source = _context(db, app)
    _, kw = _missing(db, app, jd)
    out = _run(lambda: generate_json(prompts.SYSTEM_RULES,
                                     prompts.interview_prompt(cand, jd, kw.missing_required + kw.missing_preferred, count),
                                     InterviewQuestionSet))
    removed, questions = 0, []
    for q in out.questions:
        if q.based_on_quote and not quote_is_grounded(q.based_on_quote, source):
            q = q.model_copy(update={"based_on_quote": None}); removed += 1
        questions.append(q)
    return AIResult(data=InterviewQuestionSet(questions=questions).model_dump(), injection_flags=flags, unverified_removed=removed)
