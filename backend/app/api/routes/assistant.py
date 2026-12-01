from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.ml.semantic_matcher import EmbeddingUnavailable
from app.models import User
from app.schemas.assistant import AskIn, AskOut
from app.services import rag_service
from app.services.access import owned_job

router = APIRouter(prefix="/assistant", tags=["recruiter assistant (RAG)"])


@router.post("/ask", response_model=AskOut)
def ask(body: AskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.job_id is not None:
        owned_job(db, user, body.job_id)
    return rag_service.ask(db, user, body.question, body.job_id)


@router.post("/reindex")
def reindex(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return {"chunks_indexed": rag_service.rebuild_index(db, user)}
    except EmbeddingUnavailable as exc:
        raise HTTPException(503, str(exc))
