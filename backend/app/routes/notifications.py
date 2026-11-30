from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.connection import get_db
from app.models.models import Notification, User
from app.authentication.auth import get_current_user

router = APIRouter()


@router.get("/")
def get_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(Notification).filter(Notification.user_id == str(current_user.id))
    if unread_only:
        q = q.filter(Notification.is_read == False)
    total = q.count()
    notifications = q.order_by(desc(Notification.created_at)).offset(skip).limit(limit).all()

    return {
        "total": total,
        "unread": db.query(Notification).filter(
            Notification.user_id == str(current_user.id),
            Notification.is_read == False
        ).count(),
        "items": [{
            "id": str(n.id),
            "title": n.title,
            "message": n.message,
            "notification_type": n.notification_type,
            "complaint_id": str(n.complaint_id) if n.complaint_id else None,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        } for n in notifications]
    }


@router.patch("/{notification_id}/read")
def mark_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    n = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == str(current_user.id)
    ).first()
    if n:
        n.is_read = True
        db.commit()
    return {"message": "Marked as read"}


@router.patch("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db.query(Notification).filter(
        Notification.user_id == str(current_user.id),
        Notification.is_read == False
    ).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read"}
