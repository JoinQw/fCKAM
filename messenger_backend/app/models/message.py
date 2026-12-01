from sqlalchemy import Column, Integer, BigInteger, Text, Boolean, DateTime, ForeignKey, String
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Message(Base):
    __tablename__ = "messages"

    id = Column(BigInteger, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    file_id = Column(Integer, ForeignKey("files.id", ondelete="SET NULL"), nullable=True)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    is_read = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)  # Мягкое удаление (для законодательства)

    # Reply
    reply_to_id = Column(BigInteger, ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    # Edit
    is_edited = Column(Boolean, default=False)
    # Forward
    forwarded_from_chat_id = Column(Integer, nullable=True)
    forwarded_from_username = Column(String(50), nullable=True)
    
    chat = relationship("Chat", back_populates="messages")
    sender = relationship("User", back_populates="messages", foreign_keys=[sender_id])
    reply_to = relationship("Message", remote_side=[id], uselist=False)