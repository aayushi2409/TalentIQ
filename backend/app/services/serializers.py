"""Turn ORM objects into API schemas."""
from sqlalchemy.orm import Session

from app.models import Application, Candidate, CandidateSkill
from app.models.enums import ProcessingStatus
from app.schemas.application import ApplicationOut, MatchOut
from app.schemas.candidate import ApplicationBrief, CandidateListItem, CandidateOut, ResumeOut, SkillOut
from app.services.matching_service import latest_resume


def match_out(app: Application) -> MatchOut | None:
    if not app.match_results:
        return None
    m = app.match_results[0]
    w = dict(m.weights_used or {})
    contributions, notes = w.pop("_contributions", {}), w.pop("_notes", [])
    return MatchOut(final_score=m.final_score, keyword_score=m.keyword_score, tfidf_score=m.tfidf_score,
                    semantic_score=m.semantic_score, experience_score=m.experience_score, contributions=contributions,
                    weights_used=w, matched_skills=m.matched_skills, missing_skills=m.missing_skills,
                    evidence=m.evidence, notes=notes, method_version=m.method_version, computed_at=m.computed_at)


def candidate_name(c: Candidate) -> str:
    return c.full_name or f"Candidate #{c.id}"


def application_out(app: Application, with_match: bool = True) -> ApplicationOut:
    statuses = [r.processing_status for r in app.candidate.resumes]
    status = None
    if statuses:
        status = ("failed" if all(s == ProcessingStatus.failed for s in statuses) else
                  "done" if any(s == ProcessingStatus.done for s in statuses) else "processing")
    return ApplicationOut(id=app.id, candidate_id=app.candidate_id, candidate_name=candidate_name(app.candidate),
                          job_id=app.job_id, job_title=app.job.title, stage=app.stage.value, notes=app.notes,
                          updated_at=app.updated_at, match=match_out(app) if with_match else None, processing_status=status)


def candidate_list_item(c: Candidate, skills: list[str]) -> CandidateListItem:
    statuses = [r.processing_status for r in c.resumes]
    status = ("done" if any(s == ProcessingStatus.done for s in statuses) else
              "failed" if statuses and all(s == ProcessingStatus.failed for s in statuses) else "processing")
    return CandidateListItem(id=c.id, full_name=candidate_name(c), experience_years=c.experience_years or 0,
                             top_skills=skills, processing_status=status, application_count=len(c.applications),
                             created_at=c.created_at)


def candidate_out(db: Session, c: Candidate) -> CandidateOut:
    skills = db.query(CandidateSkill).filter(CandidateSkill.candidate_id == c.id).order_by(CandidateSkill.skill_name).all()
    return CandidateOut(
        id=c.id, full_name=candidate_name(c), email=c.email, phone=c.phone, experience_years=c.experience_years or 0,
        education=c.education or [], projects=c.projects or [], work_history=c.work_history or [],
        skills=[SkillOut(name=s.skill_name, category=s.category, evidence=s.evidence_snippet) for s in skills],
        resumes=[ResumeOut(id=r.id, filename=r.original_filename, file_type=r.file_type, status=r.processing_status.value,
                           error_message=r.error_message, injection_flags=r.injection_flags or [], uploaded_at=r.uploaded_at)
                 for r in c.resumes],
        applications=[ApplicationBrief(id=a.id, job_id=a.job_id, job_title=a.job.title, stage=a.stage.value,
                                       final_score=a.match_results[0].final_score if a.match_results else None)
                      for a in c.applications],
        created_at=c.created_at)
