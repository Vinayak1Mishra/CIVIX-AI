import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import Notification


def create_notification(
    db: Session,
    user_id: str,
    title: str,
    message: str,
    notification_type: str,
    complaint_id: str = None
) -> Notification:
    """Create a notification for a user."""
    n = Notification(
        id=str(uuid.uuid4()),
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        complaint_id=complaint_id,
        is_read=False,
        created_at=datetime.utcnow()
    )
    db.add(n)
    return n
