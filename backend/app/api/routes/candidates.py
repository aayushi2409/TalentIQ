from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Candidate, CandidateSkill, User
from app.schemas.candidate import CandidateListItem, CandidateOut
from app.services import candidate_service
from app.services.access import owned_candidate
from app.services.serializers import candidate_list_item, candidate_out

router = APIRouter(prefix="/candidates", tags=["candidates"])


@router.get("", response_model=list[CandidateListItem])
def list_candidates(q: str | None = None, skill: str | None = None, limit: int = 200,
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(Candidate).filter(Candidate.owner_id == user.id)
    if q:
        query = query.filter(Candidate.full_name.ilike(f"%{q.strip()}%"))
    if skill:
        query = query.filter(Candidate.id.in_(
            db.query(CandidateSkill.candidate_id).filter(CandidateSkill.skill_name == skill.strip().lower())))
    cands = query.order_by(Candidate.created_at.desc()).limit(min(limit, 500)).all()
    skills_map: dict[int, list[str]] = {}
    for cid, name in db.query(CandidateSkill.candidate_id, CandidateSkill.skill_name) \
            .filter(CandidateSkill.candidate_id.in_([c.id for c in cands] or [0])).order_by(CandidateSkill.skill_name):
        skills_map.setdefault(cid, []).append(name)
    return [candidate_list_item(c, skills_map.get(c.id, [])) for c in cands]


@router.get("/{candidate_id}", response_model=CandidateOut)
def get_candidate(candidate_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return candidate_out(db, owned_candidate(db, user, candidate_id))


@router.delete("/{candidate_id}", status_code=204)
def delete_candidate(candidate_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Permanently deletes the candidate, resumes, stored files, applications, scores and search vectors."""
    candidate_service.delete_candidate(db, user, owned_candidate(db, user, candidate_id))
