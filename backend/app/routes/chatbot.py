import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.models import ChatbotConversation, ChatbotMessage, Complaint, User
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
            started_at=datetime.utcnow(),
            last_message_at=datetime.utcnow()
        )
        db.add(conv)
        db.flush()
    return conv


def db_complaint_lookup(complaint_id_str: str, user_id: str, db: Session, role: str):
    q = db.query(Complaint).filter(
        (Complaint.complaint_id == complaint_id_str) | (Complaint.id == complaint_id_str)
    )
    if role == "citizen":
        q = q.filter(Complaint.citizen_id == user_id)
    c = q.first()
    if not c:
        return None
    return {
        "complaint_id": c.complaint_id,
        "status": c.status.value if hasattr(c.status, "value") else (str(c.status) if c.status else "unknown"),
        "waste_category": c.waste_category,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@router.post("/message")
def send_message(
    message: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

    try:
        from chatbot.assistant import generate_response
        def lookup_fn(cid, uid):
            return db_complaint_lookup(cid, uid, db, current_user.role)

        result = generate_response(message, current_user.role, str(current_user.id), lookup_fn)
        response_text = result["response"]
        intent = result.get("intent", "general")
    except Exception as e:
        response_text = f"I'm here to help with CIVIX AI. How can I assist you today? (Service: {str(e)[:50]})"
        intent = "error"

    conv = get_or_create_conversation(db, str(current_user.id))
    conv.last_message_at = datetime.utcnow()

    # Save user message
    user_msg = ChatbotMessage(
        id=str(uuid.uuid4()),
        conversation_id=conv.id,
        role="user",
        content=message,
        intent=intent,
    )
    db.add(user_msg)

    # Save bot response
    bot_msg = ChatbotMessage(
        id=str(uuid.uuid4()),
        conversation_id=conv.id,
        role="assistant",
        content=response_text,
        intent=intent,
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
