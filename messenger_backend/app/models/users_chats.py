from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base

class UserChat(Base):
    __tablename__ = "users_chats"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    chat_id = Column(Integer, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False)

    __table_args__ = (UniqueConstraint('user_id', 'chat_id', name='_user_chat_uc'),)
    
    user = relationship("User", back_populates="chats")
    chat = relationship("Chat", back_populates="users")