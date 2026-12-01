from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from sqlalchemy.orm import Session
from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models import User
from app.models import Session as SessionModel
from jose import jwt
from app.core.config import settings
from app.api.websockets import manager
from datetime import datetime, timezone

router = APIRouter(prefix="/sessions", tags=["sessions"])


async def _broadcast_session(user_id: int, data: dict):
    await manager.broadcast_to_user(user_id, data)


@router.get("/")
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sessions = db.query(SessionModel).filter(
        SessionModel.user_id == current_user.id,
        SessionModel.is_active == True
    ).order_by(SessionModel.created_at.desc()).all()
    return sessions


@router.delete("/{session_id}")
def revoke_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    session.is_active = False
    db.commit()
    return {"status": "ok"}


@router.delete("/")
def revoke_all_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None
):
    current_token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if current_token:
        payload = jwt.decode(current_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"verify_exp": True})
        current_jti = payload.get("jti")
        if current_jti:
            db.query(SessionModel).filter(
                SessionModel.user_id == current_user.id,
                SessionModel.is_active == True,
                SessionModel.token_jti != current_jti
            ).update({"is_active": False})
        else:
            db.query(SessionModel).filter(
                SessionModel.user_id == current_user.id,
                SessionModel.is_active == True
            ).update({"is_active": False})
    else:
        db.query(SessionModel).filter(
            SessionModel.user_id == current_user.id,
            SessionModel.is_active == True
        ).update({"is_active": False})
    db.commit()
    return {"status": "ok"}
