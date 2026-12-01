from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.db.session import get_db
from app.ml.scorer import WeightError, validate_weights
from app.models import Application, Job, User
from app.parsing.file_validation import FileValidationError, validate_upload
from app.parsing.text_reader import TextExtractionError, extract_text
from app.schemas.application import ApplicationOut, WeightsIn
from app.schemas.job import ExtractIn, JobCreate, JobOut, JobUpdate
from app.services import activity_service, job_service, matching_service
from app.services.access import owned_job
from app.services.serializers import application_out

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _job_out(job: Job, count: int | None = None) -> JobOut:
    out = JobOut.model_validate(job)
    out.applicant_count = count if count is not None else len(job.applications)
    return out


def _check_weights(w: dict | None):
    if w is not None:
        try:
            validate_weights(w)
        except WeightError as exc:
            raise HTTPException(422, str(exc))


@router.post("", response_model=JobOut, status_code=201)
def create_job(body: JobCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _check_weights(body.scoring_weights)
    extracted = job_service.extract_job_requirements(body.description_text)
    job = Job(owner_id=user.id, title=body.title.strip(), description_text=body.description_text, status=body.status,
              required_skills=body.required_skills if body.required_skills is not None else extracted["required_skills"],
              preferred_skills=body.preferred_skills if body.preferred_skills is not None else extracted["preferred_skills"],
              min_experience_years=body.min_experience_years if body.min_experience_years is not None else extracted["min_experience_years"],
              responsibilities=body.responsibilities if body.responsibilities is not None else extracted["responsibilities"],
              scoring_weights=body.scoring_weights)
    db.add(job)
    db.flush()
    activity_service.log(db, user.id, "job.created", "job", job.id)
    db.commit()
    return _job_out(job, 0)


@router.post("/extract")
def extract_preview(body: ExtractIn, _: User = Depends(get_current_user)):
    """Preview what the system extracts from a job description (nothing is saved)."""
    return job_service.extract_job_requirements(body.description_text)


@router.post("/parse-file")
async def parse_job_file(file: UploadFile = File(...), _: User = Depends(get_current_user)):
    """Read a PDF/DOCX job description and return its text so the form can be filled."""
    s = get_settings()
    content = await file.read(s.max_upload_bytes + 1)
    try:
        ftype = validate_upload(file.filename or "", content, s.max_upload_bytes)
        return {"text": extract_text(content, ftype)[:30000]}
    except (FileValidationError, TextExtractionError) as exc:
        raise HTTPException(422, str(exc))


@router.get("", response_model=list[JobOut])
def list_jobs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    counts = dict(db.query(Application.job_id, func.count(Application.id)).join(Job)
                  .filter(Job.owner_id == user.id).group_by(Application.job_id).all())
    jobs = db.query(Job).filter(Job.owner_id == user.id).order_by(Job.created_at.desc()).all()
    return [_job_out(j, counts.get(j.id, 0)) for j in jobs]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _job_out(owned_job(db, user, job_id))


@router.put("/{job_id}", response_model=JobOut)
def update_job(job_id: int, body: JobUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = owned_job(db, user, job_id)
    changes = body.model_dump(exclude_unset=True)
    _check_weights(changes.get("scoring_weights"))
    for k, v in changes.items():
        setattr(job, k, v)
    activity_service.log(db, user.id, "job.updated", "job", job.id, fields=sorted(changes))
    db.commit()
    return _job_out(job)


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = owned_job(db, user, job_id)
    db.delete(job)
    activity_service.log(db, user.id, "job.deleted", "job", job_id)
    db.commit()


@router.post("/{job_id}/match")
def run_matching(job_id: int, weights: WeightsIn | None = None, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    """Score every applicant of this job. Optional body overrides the weights for this run."""
    job = owned_job(db, user, job_id)
    try:
        summary = matching_service.match_job(db, job, weights.model_dump() if weights else None)
    except WeightError as exc:
        raise HTTPException(422, str(exc))
    activity_service.log(db, user.id, "job.matched", "job", job.id, scored=summary["scored"])
    db.commit()
    return summary


@router.get("/{job_id}/ranking", response_model=list[ApplicationOut])
def ranking(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = owned_job(db, user, job_id)
    items = [application_out(a) for a in job.applications]
    return sorted(items, key=lambda a: (a.match is None, -(a.match.final_score if a.match else 0)))
