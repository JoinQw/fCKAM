from fastapi import Depends, HTTPException, status, Request, Header
from fastapi.security import OAuth2PasswordBearer
import jwt
from jwt import PyJWTError as JWTError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.core.rate_limiter import check_api_rate_limit, check_auth_rate_limit
from app.models.user import User
from app.models import Session as SessionModel
from datetime import datetime, timezone, timedelta


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def check_login_rate_limit(username: str):
    check_auth_rate_limit(username)


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_current_user(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db),
        request: Request = None
):
    if request and request.method in ("POST", "PUT", "DELETE", "PATCH"):
        client_ip = get_client_ip(request)
        check_api_rate_limit(client_ip)

    credentials_exception = HTTPException(status_code=401, detail="Invalid credentials")
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"verify_exp": True})
        user_id = int(payload.get("sub"))
        jti = payload.get("jti")
        if user_id is None or jti is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    session = db.query(SessionModel).filter(
        SessionModel.token_jti == jti,
        SessionModel.is_active == True,
        SessionModel.user_id == user_id,
        SessionModel.expires_at > datetime.now(timezone.utc)
    ).first()

    if not session:
        raise HTTPException(status_code=401, detail="Session expired or revoked")

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise credentials_exception
    return user