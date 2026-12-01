from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class ChatCreate(BaseModel):
    name: Optional[str] = None
    user_ids: List[int] = []

class ChatRead(BaseModel):
    id: int
    name: Optional[str] = None
    encryption_key: Optional[str] = None  # Ключ для сквозного шифрования
    created_at: datetime

    class Config:
        from_attributes = True

class ChatWithDetails(BaseModel):
    id: int
    name: Optional[str] = None
    created_at: datetime
    members: List[str] = []
    last_message: Optional[str] = None
    last_message_time: Optional[datetime] = None
    unread_count: int = 0

    class Config:
        from_attributes = True
