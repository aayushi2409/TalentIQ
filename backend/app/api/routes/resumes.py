from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Candidate, Resume, User
from app.parsing.file_validation import FileValidationError, validate_upload
from app.services import resume_service
from app.services.access import owned_job

router = APIRouter(prefix="/resumes", tags=["resumes"])
MAX_FILES_PER_REQUEST = 50


@router.post("/upload")
async def upload_resumes(background: BackgroundTasks, files: list[UploadFile] = File(...),
                         job_id: int | None = Form(default=None), user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    """Bulk upload. Each file is validated on its own, so one bad file never blocks the rest."""
    if len(files) > MAX_FILES_PER_REQUEST:
        raise HTTPException(413, f"Upload at most {MAX_FILES_PER_REQUEST} files at a time.")
    if job_id is not None:
        owned_job(db, user, job_id)
    s = get_settings()
    results, to_process = [], []
    for f in files:
        name = f.filename or "unnamed"
        content = await f.read(s.max_upload_bytes + 1)
        try:
            ftype = validate_upload(name, content, s.max_upload_bytes)
        except FileValidationError as exc:
            results.append({"filename": name, "status": "rejected", "reason": str(exc)})
            continue
        digest = resume_service.sha256_of(content)
        if resume_service.is_duplicate(db, user, digest):
            results.append({"filename": name, "status": "duplicate", "reason": "This exact file was already uploaded."})
            continue
        resume = resume_service.create_pending(db, user, name, content, ftype, digest, job_id)
        results.append({"filename": name, "status": "accepted", "resume_id": resume.id, "candidate_id": resume.candidate_id})
        to_process.append(resume.id)
    db.commit()
    for rid in to_process:
        background.add_task(resume_service.process_resume, rid)
    return {"results": results, "accepted": len(to_process)}


@router.get("/status")
def processing_status(ids: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Poll processing progress. `ids` is a comma-separated list of resume ids."""
    wanted = [int(i) for i in ids.split(",") if i.strip().isdigit()][:200]
    rows = db.query(Resume).join(Candidate).filter(Candidate.owner_id == user.id, Resume.id.in_(wanted)).all()
    return [{"resume_id": r.id, "candidate_id": r.candidate_id, "status": r.processing_status.value,
             "error": r.error_message} for r in rows]


@router.get("/{resume_id}/file")
def download_resume(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Authorised download. Files live outside the web root under random names."""
    r = db.query(Resume).join(Candidate).filter(Resume.id == resume_id, Candidate.owner_id == user.id).first()
    if r is None:
        raise HTTPException(404, "Resume not found")
    media = "application/pdf" if r.file_type == "pdf" else \
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(r.stored_path, media_type=media, filename=r.original_filename)
