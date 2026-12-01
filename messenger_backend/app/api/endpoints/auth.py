from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from app.core.database import get_db
from app.models import User, Session as SessionModel
from app.schemas.user import UserCreate, UserRead, UserReadWithCode
from app.schemas.token import Token
from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.password_validator import validate_password_strength
from datetime import datetime, timezone
from jose import jwt
from app.core.config import settings
from app.core.utils import generate_email_code, get_token_expiry
from app.core.email_client import send_email_via_service
from app.api.websockets import manager
from app.api.dependencies import check_login_rate_limit, get_client_ip
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


async def _broadcast_new_user(data: dict):
    """Фоновая задача для broadcast нового пользователя всем"""
    await manager.broadcast_global(data)


@router.post("/register", response_model=UserReadWithCode, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user_data.username = user_data.username.strip()
    logger.info(f"Registration attempt: username={user_data.username}, email={user_data.email}")
    
    valid, msg = validate_password_strength(user_data.password)
    if not valid:
        logger.warning(f"Password validation failed: {msg}")
        raise HTTPException(status_code=400, detail=msg)

    existing_user = db.query(User).filter(func.lower(User.username) == user_data.username.lower()).first()
    if existing_user:
        logger.warning(f"Username already exists: {user_data.username}")
        raise HTTPException(status_code=400, detail="Username already registered")

    if user_data.email:
        existing_email = db.query(User).filter(User.email == user_data.email).first()
        if existing_email:
            logger.warning(f"Email already registered: {user_data.email}")
            raise HTTPException(status_code=400, detail="Email already registered")

    hashed = get_password_hash(user_data.password)
    code = generate_email_code()
    expires = get_token_expiry()

    db_user = User(
        username=user_data.username,
        hashed_password=hashed,
        email=user_data.email,
        is_email_confirmed=False,
        email_confirmation_token=code,
        email_confirmation_token_expires=expires
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    logger.info(f"User created: id={db_user.id}, username={db_user.username}, code={code}")

    background_tasks.add_task(
        _broadcast_new_user, {
            "type": "user_registered",
            "user": {
                "id": db_user.id,
                "username": db_user.username
            }
        }
    )

    result = {
        "id": db_user.id,
        "username": db_user.username,
        "email": db_user.email,
        "created_at": db_user.created_at,
        "is_active": db_user.is_active,
    }
    if settings.DEBUG:
        result["confirmation_code"] = code
    return result


@router.get("/confirm-email")
def confirm_email(token: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.email_confirmation_token == token,
        User.email_confirmation_token_expires > datetime.now(timezone.utc)
    ).first()
    if not user:
        raise HTTPException(status_code=400, detail="Неверная или просроченная ссылка")
    user.is_email_confirmed = True
    user.email_confirmation_token = None
    user.email_confirmation_token_expires = None
    db.commit()
    return {"message": "Email подтверждён, теперь вы можете войти"}


class ResendConfirmationRequest(BaseModel):
    email: EmailStr


@router.post("/resend-confirmation")
def resend_confirmation(
    req: ResendConfirmationRequest,
    db: Session = Depends(get_db)
):
    """Повторная генерация кода подтверждения email"""
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        return {"message": "Если email зарегистрирован, письмо будет отправлено"}

    if user.is_email_confirmed:
        return {"message": "Email уже подтверждён"}

    code = generate_email_code()
    expires = get_token_expiry()
    user.email_confirmation_token = code
    user.email_confirmation_token_expires = expires
    db.commit()

    logger.info(f"Confirmation code regenerated for {user.username}: {code}")

    if settings.DEBUG:
        return {"confirmation_code": code, "message": "Код подтверждения сгенерирован"}
    return {"message": "Код подтверждения сгенерирован"}

@router.post("/login", response_model=Token)
def login(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db),
        request: Request = None
):
    check_login_rate_limit(form_data.username)

    user = db.query(User).filter(func.lower(User.username) == form_data.username.lower()).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    if not user.is_email_confirmed:
        # TEMPORARY: Skip email confirmation check for development
        # raise HTTPException(status_code=403, detail="Email не подтверждён. Проверьте почту.")
        logger.warning(f"Login allowed for unconfirmed email: {user.email}")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    access_token = create_access_token(data={"sub": str(user.id)})
    payload = jwt.decode(access_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"verify_exp": True})
    jti = payload["jti"]
    exp = payload["exp"]

    session = SessionModel(
        user_id=user.id,
        token_jti=jti,
        expires_at=datetime.fromtimestamp(exp, tz=timezone.utc),
        ip_address=get_client_ip(request) if request else None,
        user_agent=request.headers.get("user-agent", "")[:255] if request else None
    )
    db.add(session)
    db.commit()

    return {"access_token": access_token, "token_type": "bearer"}