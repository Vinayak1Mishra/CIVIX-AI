import uuid
from datetime import timedelta
from fastapi import APIRouter, Depends, Body
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import CITY_UTC_OFFSET_MINUTES
from app.database.connection import get_db
from app.models.models import Assignment, ChatbotConversation, ChatbotMessage, Complaint, User, utcnow
from app.authentication.auth import get_current_user

router = APIRouter()


def get_or_create_conversation(db: Session, user_id: str) -> ChatbotConversation:
    conv = db.query(ChatbotConversation).filter(
        ChatbotConversation.user_id == user_id
    ).order_by(ChatbotConversation.started_at.desc()).first()

    if not conv:
        conv = ChatbotConversation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            started_at=utcnow(),
            last_message_at=utcnow()
        )
        db.add(conv)
        db.flush()
    return conv


def _visible_to(db: Session, user: User):
    """Citizens see their own complaints, workers their tasks, admins everything."""
    q = db.query(Complaint)
    if user.role == "citizen":
        return q.filter(Complaint.citizen_id == str(user.id))
    if user.role == "worker":
        return q.join(Assignment, Assignment.complaint_id == Complaint.id).filter(Assignment.worker_id == str(user.id))
    return q


def _summary(c: Complaint) -> dict:
    open_sla = c.sla_record if c.sla_record and c.status not in ("resolved", "rejected") else None
    ist = lambda d: (d + timedelta(minutes=CITY_UTC_OFFSET_MINUTES)).strftime("%d %b %Y, %I:%M %p") if d else None
    return {"complaint_id": c.complaint_id, "title": c.title, "status": c.status,
            "waste_category": c.waste_category, "submitted": ist(c.created_at),
            "deadline": ist(open_sla.deadline_at) if open_sla else None}


@router.post("/message")
def send_message(
    message: str = Body(..., embed=True, min_length=1, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from chatbot.assistant import generate_response

    def lookup(code, _user_id):
        c = _visible_to(db, current_user).filter(Complaint.complaint_id == code).first()
        return _summary(c) if c else None

    def recent(_user_id):
        return [_summary(c) for c in _visible_to(db, current_user).order_by(desc(Complaint.created_at)).limit(5)]

    result = generate_response(message, current_user.role, str(current_user.id), lookup, recent)
    response_text, intent = result["response"], result["intent"]

    conv = get_or_create_conversation(db, str(current_user.id))
    conv.last_message_at = utcnow()

    # Save user message
    user_msg = ChatbotMessage(
        id=str(uuid.uuid4()),
        conversation_id=conv.id,
        role="user",
        content=message,
        intent=intent,
        created_at=utcnow(),
    )
    db.add(user_msg)

    # Save bot response
    bot_msg = ChatbotMessage(
        id=str(uuid.uuid4()),
        conversation_id=conv.id,
        role="assistant",
        content=response_text,
        intent=intent,
        created_at=utcnow() + timedelta(milliseconds=1),  # keeps the reply after the question
    )
    db.add(bot_msg)
    db.commit()

    return {
        "response": response_text,
        "intent": intent,
        "conversation_id": str(conv.id)
    }


@router.get("/history")
def get_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conv = db.query(ChatbotConversation).filter(
        ChatbotConversation.user_id == str(current_user.id)
    ).order_by(ChatbotConversation.started_at.desc()).first()

    if not conv:
        return []

    messages = db.query(ChatbotMessage).filter(
        ChatbotMessage.conversation_id == conv.id
    ).order_by(ChatbotMessage.created_at).all()

    return [{
        "id": str(m.id),
        "role": m.role,
        "content": m.content,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    } for m in messages]


@router.delete("/history")
def clear_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Start a fresh conversation."""
    ids = [i for (i,) in db.query(ChatbotConversation.id).filter(ChatbotConversation.user_id == str(current_user.id))]
    if ids:
        db.query(ChatbotMessage).filter(ChatbotMessage.conversation_id.in_(ids)).delete()
        db.query(ChatbotConversation).filter(ChatbotConversation.id.in_(ids)).delete()
        db.commit()
    return {"message": "Conversation cleared"}
