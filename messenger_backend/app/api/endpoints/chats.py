from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, desc, func
from typing import List
from datetime import datetime, timezone
import base64
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.api.websockets import manager
from app.models.user import User
from app.models.chat import Chat
from app.models.users_chats import UserChat
from app.models.message import Message
from app.schemas.chat import ChatCreate, ChatRead, ChatWithDetails

router = APIRouter(prefix="/api/chats", tags=["chats"])

# ВАЖНО: Сообщения шифруются на клиенте (E2E). Сервер хранит только ciphertext.
# Сервер НИКОГДА не должен расшифровывать содержимое сообщений.

def _preview_message_content(content: str | None) -> str | None:
    """Возвращает превью зашифрованного содержимого (без расшифровки)"""
    if not content:
        return None
    # Возвращаем зашифрованное содержимое как есть (client-side decryption)
    return content[:50] + "..." if len(content) > 50 else content


async def _broadcast_chat_created(data: dict, member_ids: list[int]):
    """Фоновая задача для broadcast создания чата только участникам"""
    await manager.broadcast_to_users(member_ids, data)


@router.get("/", response_model=List[ChatWithDetails])
def get_my_chats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить все чаты текущего пользователя (с оптимизированными запросами)"""
    user_chats = db.query(UserChat).filter(UserChat.user_id == current_user.id).all()
    chat_ids = [uc.chat_id for uc in user_chats]
    
    if not chat_ids:
        return []
    
    chats = db.query(Chat).filter(Chat.id.in_(chat_ids)).all()
    chat_id_set = set(chat_ids)
    
    # 1. Bulk: все участники для всех чатов (2 запроса вместо N)
    member_rows = (
        db.query(UserChat.chat_id, User.username)
        .join(User, UserChat.user_id == User.id)
        .filter(UserChat.chat_id.in_(chat_id_set))
        .all()
    )
    members_by_chat: dict[int, list[str]] = {}
    for chat_id, username in member_rows:
        members_by_chat.setdefault(chat_id, []).append(username)
    
    # 2. Bulk: последнее сообщение для каждого чата через подзапрос с MAX(timestamp)
    last_msg_subq = (
        db.query(
            Message.chat_id,
            func.max(Message.timestamp).label('max_ts')
        )
        .filter(Message.chat_id.in_(chat_id_set), Message.is_deleted == False)
        .group_by(Message.chat_id)
        .subquery()
    )
    last_msgs = (
        db.query(Message.chat_id, Message.content, Message.timestamp)
        .join(last_msg_subq, and_(
            Message.chat_id == last_msg_subq.c.chat_id,
            Message.timestamp == last_msg_subq.c.max_ts
        ))
        .all()
    )
    last_msg_by_chat = {chat_id: (content, ts) for chat_id, content, ts in last_msgs}
    
    # 3. Bulk: unread count для каждого чата
    unread_rows = (
        db.query(
            Message.chat_id,
            func.count(Message.id).label('unread')
        )
        .filter(
            Message.chat_id.in_(chat_id_set),
            Message.sender_id != current_user.id,
            Message.is_read == False
        )
        .group_by(Message.chat_id)
        .all()
    )
    unread_by_chat = dict(unread_rows)
    
    result = []
    for chat in chats:
        members = members_by_chat.get(chat.id, [])
        last_info = last_msg_by_chat.get(chat.id)
        last_content = last_info[0] if last_info else None
        last_time = last_info[1] if last_info else None
        
        result.append(ChatWithDetails(
            id=chat.id,
            name=chat.name,
            created_at=chat.created_at,
            members=members,
            last_message=_preview_message_content(last_content),
            last_message_time=last_time,
            unread_count=unread_by_chat.get(chat.id, 0) or 0
        ))
    
    return result


@router.post("/", response_model=ChatRead)
def create_chat(
    chat_data: ChatCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Создать новый чат"""
    chat = Chat(name=chat_data.name, creator_id=current_user.id)
    db.add(chat)
    db.commit()
    db.refresh(chat)

    # Добавляем текущего пользователя
    user_chat = UserChat(user_id=current_user.id, chat_id=chat.id)
    db.add(user_chat)

    # Добавляем остальных участников
    member_ids = [current_user.id] + chat_data.user_ids
    for uid in chat_data.user_ids:
        if uid != current_user.id:
            uc = UserChat(user_id=uid, chat_id=chat.id)
            db.add(uc)

    db.commit()
    db.refresh(chat)

    # Получаем usernames участников
    members = db.query(User).filter(User.id.in_(member_ids)).all()
    member_usernames = [m.username for m in members]

    # Broadcast уведомление только участникам чата
    background_tasks.add_task(
        _broadcast_chat_created, {
            "type": "chat_created",
            "chat": {
                "id": chat.id,
                "name": chat.name,
                "members": member_usernames,
                "last_message": None,
                "last_message_time": None
            }
        },
        member_ids
    )

    return chat


@router.get("/{chat_id}", response_model=ChatWithDetails)
def get_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить конкретный чат"""
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    # Проверяем, что пользователь участник
    membership = db.query(UserChat).filter(
        and_(UserChat.chat_id == chat_id, UserChat.user_id == current_user.id)
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this chat")
    
    members = db.query(User).join(UserChat).filter(UserChat.chat_id == chat.id).all()
    last_msg = db.query(Message).filter(Message.chat_id == chat.id).order_by(desc(Message.timestamp)).first()
    
    return ChatWithDetails(
        id=chat.id,
        name=chat.name,
        created_at=chat.created_at,
        members=[m.username for m in members],
        last_message=_preview_message_content(last_msg.content) if last_msg else None,
        last_message_time=last_msg.timestamp if last_msg else None,
        unread_count=0
    )


@router.post("/{chat_id}/join")
def join_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Присоединиться к чату (только по приглашению)"""
    raise HTTPException(
        status_code=403,
        detail="Присоединение к чату недоступно. Вы можете быть добавлены только создателем чата."
    )


@router.post("/{chat_id}/leave")
def leave_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Покинуть чат"""
    membership = db.query(UserChat).filter(
        and_(UserChat.chat_id == chat_id, UserChat.user_id == current_user.id)
    ).first()
    if not membership:
        raise HTTPException(status_code=404, detail="Not a member of this chat")
    
    db.delete(membership)
    db.commit()
    return {"status": "left"}


@router.delete("/{chat_id}")
def delete_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Удалить чат (только создатель)"""
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    if chat.creator_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only chat creator can delete this chat")

    db.delete(chat)
    db.commit()
    return {"status": "deleted"}


@router.get("/encryption-keys/batch")
def get_encryption_keys_batch(
    chat_ids: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить ключи шифрования для нескольких чатов за один запрос"""
    try:
        ids = [int(x.strip()) for x in chat_ids.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid chat_ids format")

    if not ids:
        return {}

    # Проверяем членство во всех чатах
    memberships = db.query(UserChat).filter(
        UserChat.chat_id.in_(ids),
        UserChat.user_id == current_user.id
    ).all()
    member_chat_ids = {m.chat_id for m in memberships}

    chats = db.query(Chat).filter(Chat.id.in_(member_chat_ids)).all()
    return {str(c.id): c.encryption_key for c in chats}


@router.get("/{chat_id}/encryption-key")
def get_encryption_key(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить ключ шифрования для чата"""
    # Проверяем членство
    membership = db.query(UserChat).filter(
        and_(UserChat.chat_id == chat_id, UserChat.user_id == current_user.id)
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this chat")
    
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    return {"chat_id": chat_id, "encryption_key": chat.encryption_key}


@router.post("/{chat_id}/encryption-key")
def set_encryption_key(
    chat_id: int,
    key_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Установить ключ шифрования для чата (любой участник чата)"""
    # Проверяем членство
    membership = db.query(UserChat).filter(
        and_(UserChat.chat_id == chat_id, UserChat.user_id == current_user.id)
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this chat")

    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    encryption_key = key_data.get("encryption_key")
    if not encryption_key:
        raise HTTPException(status_code=400, detail="encryption_key is required")
    
    # Валидация формата ключа (должен быть base64 и правильной длины)
    try:
        key_bytes = base64.b64decode(encryption_key)
        if len(key_bytes) not in (16, 24, 32):  # AES-128, AES-192, AES-256
            raise HTTPException(status_code=400, detail="Invalid key length. Must be 16, 24, or 32 bytes")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid base64 encoding")
    
    # Если ключ уже установлен и новый отличается — запрещаем перезапись
    if chat.encryption_key and chat.encryption_key != encryption_key:
        raise HTTPException(
            status_code=409,
            detail="Encryption key already set. Use the existing key from the server."
        )
    
    chat.encryption_key = encryption_key
    db.commit()
    db.refresh(chat)
    
    # Broadcast ключ другим участникам чата
    async def broadcast_key():
        await manager.broadcast(chat_id, {
            "type": "encryption_key_updated",
            "chat_id": chat_id,
            "encryption_key": encryption_key
        })
    
    background_tasks.add_task(broadcast_key)
    
    return {"status": "ok", "chat_id": chat_id}
