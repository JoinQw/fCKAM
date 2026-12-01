from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Chat(Base):
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=True)
    encryption_key = Column(Text, nullable=True)  # AES-GCM ключ для сквозного шифрования
    creator_id = Column(Integer, nullable=True)  # ID создателя чата
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    users = relationship("UserChat", back_populates="chat", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="chat", cascade="all, delete-orphan")