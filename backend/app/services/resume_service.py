"""Saving uploaded resumes and processing them in the background."""
import hashlib
import logging
import os
import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.genai.injection_guard import detect
from app.models import Application, Candidate, CandidateSkill, Resume, User
from app.models.enums import ProcessingStatus
from app.parsing.extractor import parse_resume
from app.parsing.sanitizer import sanitize_text
from app.parsing.text_reader import TextExtractionError, extract_text
from app.services import activity_service, rag_service

log = logging.getLogger(__name__)


def sha256_of(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def store_file(content: bytes, file_type: str) -> str:
    """Save under a random UUID name (the user's filename is never used on disk)."""
    folder = get_settings().upload_dir
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{uuid.uuid4().hex}.{file_type}")
    with open(path, "wb") as fh:
        fh.write(content)
    os.chmod(path, 0o600)
    return path


def is_duplicate(db: Session, user: User, digest: str) -> bool:
    return db.query(Resume.id).join(Candidate).filter(Candidate.owner_id == user.id, Resume.sha256 == digest).first() is not None


def create_pending(db: Session, user: User, filename: str, content: bytes, file_type: str, digest: str,
                   job_id: int | None) -> Resume:
    cand = Candidate(owner_id=user.id)
    db.add(cand)
    db.flush()
    safe_name = os.path.basename(filename)[:200]
    resume = Resume(candidate_id=cand.id, original_filename=safe_name, stored_path=store_file(content, file_type),
                    file_type=file_type, file_size=len(content), sha256=digest, processing_status=ProcessingStatus.pending)
    db.add(resume)
    if job_id is not None:
        db.add(Application(candidate_id=cand.id, job_id=job_id, updated_by=user.id))
    db.flush()
    activity_service.log(db, user.id, "resume.uploaded", "resume", resume.id, file_type=file_type, size=len(content))
    return resume


def process_resume(resume_id: int) -> None:
    """Background task: extract text -> parse -> sanitize -> save skills -> index chunks.
    Uses its own DB session because the request session is closed by then."""
    db = SessionLocal()
    try:
        resume = db.get(Resume, resume_id)
        if resume is None:
            return
        resume.processing_status = ProcessingStatus.processing
        db.commit()
        try:
            with open(resume.stored_path, "rb") as fh:
                content = fh.read()
            raw = extract_text(content, resume.file_type)
            parsed = parse_resume(raw)
            cand = resume.candidate
            cand.full_name = parsed["full_name"] or f"Candidate #{cand.id}"
            cand.email, cand.phone = parsed["email"], parsed["phone"]
            cand.education, cand.projects = parsed["education"], parsed["projects"]
            cand.work_history, cand.experience_years = parsed["work_history"], parsed["experience_years"]
            db.query(CandidateSkill).filter(CandidateSkill.candidate_id == cand.id).delete()
            db.add_all(CandidateSkill(candidate_id=cand.id, skill_name=s["name"], category=s["category"],
                                      evidence_snippet=s["evidence"]) for s in parsed["skills"])
            sanitized = sanitize_text(raw, parsed["full_name"], parsed["email"], parsed["phone"])
            resume.raw_text, resume.sanitized_text = raw, sanitized
            resume.injection_flags = detect(raw)
            resume.error_message = rag_service.index_resume(db, resume, sanitized)  # warning only, not a failure
            resume.processing_status = ProcessingStatus.done
            db.commit()
        except (TextExtractionError, OSError) as exc:
            db.rollback()
            resume = db.get(Resume, resume_id)
            resume.processing_status, resume.error_message = ProcessingStatus.failed, str(exc)[:500]
            db.commit()
        except Exception:
            log.exception("Resume processing failed (resume_id=%s)", resume_id)
            db.rollback()
            resume = db.get(Resume, resume_id)
            resume.processing_status = ProcessingStatus.failed
            resume.error_message = "Unexpected error while processing this file."
            db.commit()
    finally:
        db.close()
