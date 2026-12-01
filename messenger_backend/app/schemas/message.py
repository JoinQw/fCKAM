from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=65536)
    reply_to_id: Optional[int] = None
    file_ids: List[int] = []

class MessageEdit(BaseModel):
    content: str = Field(..., min_length=1, max_length=65536)

class MessageForward(BaseModel):
    target_chat_id: int

class ReplyInfo(BaseModel):
    id: int
    sender_username: str
    content: str

    class Config:
        from_attributes = True


class FileInfo(BaseModel):
    id: int
    sender_id: int
    filename: str
    file_type: str
    file_size: int

    class Config:
        from_attributes = True


class MessageRead(BaseModel):
    id: int
    chat_id: int
    sender_id: int
    sender_username: str
    content: str
    timestamp: datetime
    is_read: bool
    is_deleted: bool = False
    is_edited: bool = False
    reply_to_id: Optional[int] = None
    reply_to: Optional[ReplyInfo] = None
    forwarded_from_chat_id: Optional[int] = None
    forwarded_from_username: Optional[str] = None
    files: List[FileInfo] = []

    class Config:
        from_attributes = True
