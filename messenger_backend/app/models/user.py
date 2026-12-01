from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, nullable=True)      # текущий подтверждённый email
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Поля для подтверждения email при регистрации
    is_email_confirmed = Column(Boolean, default=False)
    email_confirmation_token = Column(String(64), unique=True, nullable=True)
    email_confirmation_token_expires = Column(DateTime(timezone=True), nullable=True)

    # Поля для смены email
    new_email = Column(String(100), nullable=True)               # временный email
    email_change_token = Column(String(64), unique=True, nullable=True)
    email_change_token_expires = Column(DateTime(timezone=True), nullable=True)

    # Поля для E2E шифрования (публичный RSA ключ)
    public_key = Column(Text, nullable=True)                     # публичный ключ для E2E

    # Связи
    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    chats = relationship("UserChat", back_populates="user", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="sender", foreign_keys="Message.sender_id")