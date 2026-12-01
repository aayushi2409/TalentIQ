"""Ownership checks. Every record belongs to one recruiter; others get a 404 (not 403),
so the existence of someone else's record is not revealed."""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Application, Candidate, Job, User


def owned_job(db: Session, user: User, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None or job.owner_id != user.id:
        raise HTTPException(404, "Job not found")
    return job


def owned_candidate(db: Session, user: User, candidate_id: int) -> Candidate:
    cand = db.get(Candidate, candidate_id)
    if cand is None or cand.owner_id != user.id:
        raise HTTPException(404, "Candidate not found")
    return cand


def owned_application(db: Session, user: User, application_id: int) -> Application:
    app = db.get(Application, application_id)
    if app is None or app.job.owner_id != user.id or app.candidate.owner_id != user.id:
        raise HTTPException(404, "Application not found")
    return app
