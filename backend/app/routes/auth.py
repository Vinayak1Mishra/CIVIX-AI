import secrets
import time
import uuid
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.authentication.auth import create_access_token, get_current_user, get_password_hash, verify_password
from app.config import STAFF_ACCESS_CODE
from app.database.connection import get_db
from app.models.models import User
from app.schemas.schemas import Token, UserCreate, UserLogin, UserResponse

router = APIRouter()

# Slows down password guessing: 8 wrong tries per address and account in 5 minutes
MAX_FAILURES, WINDOW_SECONDS = 8, 300
_failures = defaultdict(deque)


def _recent_failures(key) -> deque:
    q = _failures[key]
    while q and q[0] < time.monotonic() - WINDOW_SECONDS:
        q.popleft()
    return q


def _session(user: User) -> Token:
    return Token(access_token=create_access_token({"sub": str(user.id), "role": user.role}),
                 user=UserResponse.model_validate(user))


def find_user(db: Session, email: str):
    return db.query(User).filter(func.lower(User.email) == email.lower()).first()


@router.get("/options")
def registration_options():
    """Tells the sign-up page whether staff can register themselves with a code."""
    return {"staff_registration": bool(STAFF_ACCESS_CODE)}


@router.post("/register", response_model=Token, status_code=201)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    if user_data.role != "citizen":
        if not STAFF_ACCESS_CODE:
            raise HTTPException(403, "Worker and admin accounts are created by an administrator.")
        if not secrets.compare_digest((user_data.staff_code or "").encode(), STAFF_ACCESS_CODE.encode()):
            raise HTTPException(403, "The staff access code is not correct.")
    if find_user(db, user_data.email):
        raise HTTPException(400, "This email is already registered. Please sign in.")

    user = User(id=str(uuid.uuid4()), email=user_data.email.lower(), full_name=user_data.full_name,
                hashed_password=get_password_hash(user_data.password), role=user_data.role, is_active=True)
    db.add(user)
    db.commit()
    return _session(user)


@router.post("/login", response_model=Token)
def login(credentials: UserLogin, request: Request, db: Session = Depends(get_db)):
    key = (request.client.host if request.client else "", credentials.email.lower())
    failures = _recent_failures(key)
    if len(failures) >= MAX_FAILURES:
        raise HTTPException(429, "Too many wrong attempts. Please wait a few minutes and try again.")
    user = find_user(db, credentials.email)
    if not user or not verify_password(credentials.password, user.hashed_password):
        failures.append(time.monotonic())
        raise HTTPException(401, "The email or password is not correct.")
    if not user.is_active:
        raise HTTPException(403, "This account has been deactivated. Please contact the administrator.")
    _failures.pop(key, None)
    return _session(user)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
