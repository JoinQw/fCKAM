from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
import base64

router = APIRouter(prefix="/api/keys", tags=["encryption-keys"])


class PublicKeyUpdate(BaseModel):
    public_key: str


class EncryptedKeyShare(BaseModel):
    chat_id: int
    encrypted_key: str
    recipient_id: int


@router.post("/public-key")
def set_public_key(
    key_data: PublicKeyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not key_data.public_key:
        raise HTTPException(status_code=400, detail="Public key is required")

    try:
        key_bytes = base64.b64decode(key_data.public_key)
        if len(key_bytes) > 4096:
            raise HTTPException(status_code=400, detail="Public key too large")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid base64 encoding")

    current_user.public_key = key_data.public_key
    db.commit()
    return {"status": "ok", "message": "Public key updated"}


@router.get("/public-key/{user_id}")
def get_public_key(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.public_key:
        raise HTTPException(status_code=404, detail="User has no public key set")

    return {"user_id": user_id, "public_key": user.public_key}


@router.get("/my-public-key")
def get_my_public_key(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return {
        "user_id": current_user.id,
        "public_key": current_user.public_key
    }
