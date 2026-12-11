from sqlalchemy.orm import Session
from app.models.models import UserActivity


def log_activity(db: Session, user_id: int, action_type: str, description: str) -> None:
    """Record a user activity event for the dashboard timeline."""
    db.add(UserActivity(user_id=user_id, action_type=action_type, description=description[:250]))
