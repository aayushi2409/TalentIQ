"""Genuine deletion: database rows, stored files and search vectors."""
import logging
import os

from sqlalchemy.orm import Session

from app.genai.rag import vector_store
from app.models import Candidate, ResumeChunk, User
from app.services import activity_service

log = logging.getLogger(__name__)


def delete_candidate(db: Session, user: User, candidate: Candidate) -> None:
    chunk_ids = [c.id for c in db.query(ResumeChunk.id).filter(ResumeChunk.candidate_id == candidate.id)]
    paths = [r.stored_path for r in candidate.resumes]
    cid = candidate.id
    db.delete(candidate)  # cascades: resumes, chunks, skills, applications, matches, interviews
    activity_service.log(db, user.id, "candidate.deleted", "candidate", cid)  # id only, no personal data
    db.commit()
    for p in paths:
        try:
            os.remove(p)
        except FileNotFoundError:
            pass
        except OSError as exc:
            log.warning("Could not delete file %s: %s", p, exc)
    try:
        vector_store.remove(chunk_ids)
    except Exception as exc:
        log.warning("Could not remove vectors: %s", exc)
