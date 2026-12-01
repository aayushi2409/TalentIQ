from sqlalchemy.orm import Session

from app.models import ActivityLog


def log(db: Session, user_id: int | None, action: str, entity_type: str, entity_id: int | None = None, **extra) -> None:
    """Add an audit-log row. Never pass names, emails or phone numbers in `extra`."""
    db.add(ActivityLog(user_id=user_id, action=action, entity_type=entity_type, entity_id=entity_id, extra=extra))
