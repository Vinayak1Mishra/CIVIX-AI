import uuid

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.models.models import Notification, User, utcnow
from app.websocket.manager import manager

_PENDING = "pending_notifications"


def create_notification(db: Session, user_id: str, title: str, message: str,
                        notification_type: str, complaint_id: str = None) -> Notification:
    """Create a notification. It is pushed to the user's open browser tabs once the data is saved."""
    n = Notification(
        id=str(uuid.uuid4()), user_id=str(user_id), title=title, message=message,
        notification_type=notification_type, complaint_id=complaint_id, is_read=False, created_at=utcnow(),
    )
    db.add(n)
    db.info.setdefault(_PENDING, []).append((str(user_id), {
        "type": "notification", "id": n.id, "title": title, "message": message,
        "notification_type": notification_type, "complaint_id": complaint_id,
        "is_read": False, "created_at": n.created_at.isoformat(),
    }))
    return n


def notify_admins(db: Session, title: str, message: str, notification_type: str, complaint_id: str = None):
    for (admin_id,) in db.query(User.id).filter(User.role == "admin", User.is_active.is_(True)):
        create_notification(db, admin_id, title, message, notification_type, complaint_id)


@event.listens_for(Session, "after_commit")
def _push(session):
    for user_id, payload in session.info.pop(_PENDING, []):
        manager.push(user_id, payload)


@event.listens_for(Session, "after_rollback")
def _discard(session):
    session.info.pop(_PENDING, None)
