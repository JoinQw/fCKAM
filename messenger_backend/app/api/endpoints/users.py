from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import List
import asyncio
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.api.websockets import manager
from app.models.user import User
from app.schemas.user import UserReadWithId, UserUpdate, EmailChangeRequest
from app.core.utils import generate_email_token, get_token_expiry
from app.core.security import verify_password
from app.core.email_client import send_email_via_service as send_email

from app.core.utils import generate_email_token, get_token_expiry
from datetime import datetime, timezone


router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/", response_model=List[UserReadWithId])
def get_users(
    skip: int = 0,
    limit: int = 100,
    search: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(User).filter(User.id != current_user.id)
    if search:
        query = query.filter(func.lower(User.username).contains(search.lower()))
    users = query.offset(skip).limit(limit).all()
    return users

@router.get("/me", response_model=UserReadWithId)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user

@router.put("/me", response_model=UserReadWithId)
def update_my_profile(
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if user_update.username:
        existing = db.query(User).filter(func.lower(User.username) == user_update.username.lower(), User.id != current_user.id).first()
        if existing:
            raise HTTPException(400, "Username already taken")
        current_user.username = user_update.username
    if user_update.email is not None:
        existing = db.query(User).filter(User.email == user_update.email, User.id != current_user.id).first()
        if existing:
            raise HTTPException(400, "Email already taken")
        current_user.email = user_update.email
    db.commit()
    db.refresh(current_user)
    return current_user

@router.post("/request-email-change")
def request_email_change(
    req: EmailChangeRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Проверка пароля
    if not verify_password(req.password, current_user.hashed_password):
        raise HTTPException(400, "Неверный пароль")

    # Проверка, что новый email не занят
    existing = db.query(User).filter(User.email == req.new_email).first()
    if existing:
        raise HTTPException(400, "Email уже зарегистрирован")

    token = generate_email_token()
    expires = get_token_expiry(hours=24)

    current_user.new_email = req.new_email
    current_user.email_change_token = token
    current_user.email_change_token_expires = expires
    db.commit()

    confirm_url = f"http://localhost:8000/api/users/confirm-email-change?token={token}"
    body = f"Для подтверждения смены email на {req.new_email} перейдите по ссылке: {confirm_url}"
    background_tasks.add_task(send_email, req.new_email, "Подтверждение смены email", body)

    return {"message": "Письмо отправлено на новый email"}

@router.get("/confirm-email-change")
def confirm_email_change(token: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.email_change_token == token,
        User.email_change_token_expires > datetime.now(timezone.utc)
    ).first()
    if not user:
        raise HTTPException(400, "Неверная или просроченная ссылка")
    if not user.new_email:
        raise HTTPException(400, "Нет запроса на смену email")

    user.email = user.new_email
    user.new_email = None
    user.email_change_token = None
    user.email_change_token_expires = None
    user.is_email_confirmed = True
    db.commit()
    return {"message": "Email успешно изменён"}
