from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Application, Interview, Job, User
from app.schemas.application import (ApplicationCreate, ApplicationOut, InterviewCreate, InterviewOut, StageUpdate)
from app.schemas.assistant import AIResult
from app.services import activity_service, genai_service
from app.services.access import owned_application, owned_candidate, owned_job
from app.services.serializers import application_out

router = APIRouter(prefix="/applications", tags=["applications & pipeline"])


@router.post("", response_model=ApplicationOut, status_code=201)
def create_application(body: ApplicationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Link an existing candidate to a job. A candidate can apply to many jobs, but only once per job."""
    owned_candidate(db, user, body.candidate_id)
    owned_job(db, user, body.job_id)
    app = Application(candidate_id=body.candidate_id, job_id=body.job_id, updated_by=user.id)
    db.add(app)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This candidate is already linked to this job")
    activity_service.log(db, user.id, "application.created", "application", app.id)
    db.commit()
    return application_out(app)


@router.get("", response_model=list[ApplicationOut])
def list_applications(job_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Application).join(Job).filter(Job.owner_id == user.id)
    if job_id is not None:
        q = q.filter(Application.job_id == job_id)
    return [application_out(a) for a in q.order_by(Application.updated_at.desc()).all()]


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return application_out(owned_application(db, user, application_id))


@router.patch("/{application_id}/stage", response_model=ApplicationOut)
def update_stage(application_id: int, body: StageUpdate, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    """Stage changes are always made by a human recruiter. Nothing in the system moves a candidate automatically."""
    app = owned_application(db, user, application_id)
    previous = app.stage.value
    app.stage = body.stage
    if body.notes is not None:
        app.notes = body.notes
    app.updated_by = user.id
    activity_service.log(db, user.id, "application.stage_changed", "application", app.id,
                         from_stage=previous, to_stage=body.stage.value)
    db.commit()
    return application_out(app)


@router.delete("/{application_id}", status_code=204)
def delete_application(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = owned_application(db, user, application_id)
    db.delete(app)
    activity_service.log(db, user.id, "application.deleted", "application", application_id)
    db.commit()


@router.get("/{application_id}/interviews", response_model=list[InterviewOut])
def list_interviews(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = owned_application(db, user, application_id)
    return [InterviewOut(id=i.id, application_id=i.application_id, scheduled_at=i.scheduled_at, questions=i.questions,
                         notes=i.notes, status=i.status.value) for i in app.interviews]


@router.post("/{application_id}/interviews", response_model=InterviewOut, status_code=201)
def create_interview(application_id: int, body: InterviewCreate, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    app = owned_application(db, user, application_id)
    iv = Interview(application_id=app.id, interviewer_id=user.id, scheduled_at=body.scheduled_at,
                   questions=body.questions, notes=body.notes)
    db.add(iv)
    db.flush()
    activity_service.log(db, user.id, "interview.created", "interview", iv.id)
    db.commit()
    return InterviewOut(id=iv.id, application_id=iv.application_id, scheduled_at=iv.scheduled_at, questions=iv.questions,
                        notes=iv.notes, status=iv.status.value)


@router.post("/{application_id}/ai/summary", response_model=AIResult)
def ai_summary(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return genai_service.summarize(db, owned_application(db, user, application_id))


@router.post("/{application_id}/ai/skill-gap", response_model=AIResult)
def ai_skill_gap(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return genai_service.skill_gap(db, owned_application(db, user, application_id))


@router.post("/{application_id}/ai/interview-questions", response_model=AIResult)
def ai_questions(application_id: int, count: int = 8, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return genai_service.interview_questions(db, owned_application(db, user, application_id), max(3, min(count, 12)))
