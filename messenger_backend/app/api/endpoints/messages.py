from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, desc, func
from typing import List
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.api.websockets import manager
from app.models.user import User
from app.models.chat import Chat
from app.models.users_chats import UserChat
from app.models.message import Message
from app.models.file import File
from app.schemas.message import MessageCreate, MessageRead, MessageEdit, MessageForward, ReplyInfo, FileInfo

# ВАЖНО: Сообщения шифруются на клиенте (E2E). Сервер хранит только ciphertext.
# Сервер НИКОГДА не должен расшифровывать содержимое сообщений.

router = APIRouter(prefix="/api/chats/{chat_id}/messages", tags=["messages"])


def _check_membership(db: Session, chat_id: int, user_id: int):
    membership = db.query(UserChat).filter(
        and_(UserChat.chat_id == chat_id, UserChat.user_id == user_id)
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this chat")


def _build_reply_info(db: Session, reply_to_id: int) -> dict | None:
    if not reply_to_id:
        return None
    reply_msg = db.query(Message, User.username).join(
        User, Message.sender_id == User.id
    ).filter(Message.id == reply_to_id).first()
    if not reply_msg:
        return None
    msg, username = reply_msg

    # Возвращаем ciphertext как есть (client-side decryption)
    preview_content = "[Зашифровано]"
    if isinstance(msg.content, str) and msg.content:
        preview_content = msg.content[:100]

    return ReplyInfo(
        id=msg.id,
        sender_username=username,
        content=preview_content
    )


def _get_files_info(db: Session, message_id: int) -> List[FileInfo]:
    files = db.query(File).filter(File.message_id == message_id).all()
    return [
        FileInfo(
            id=f.id,
            sender_id=f.sender_id,
            filename=f.filename,
            file_type=f.file_type,
            file_size=f.file_size
        )
        for f in files
    ]


def _msg_to_response(msg: Message, username: str, db: Session) -> MessageRead:
    # Возвращаем ciphertext как есть (client-side decryption)
    encrypted_content = msg.content if msg.content else "[Зашифровано]"

    reply_info = _build_reply_info(db, msg.reply_to_id)
    files_info = _get_files_info(db, msg.id)

    return MessageRead(
        id=msg.id,
        chat_id=msg.chat_id,
        sender_id=msg.sender_id,
        sender_username=username,
        content=encrypted_content,
        timestamp=msg.timestamp,
        is_read=msg.is_read,
        is_deleted=msg.is_deleted or False,
        is_edited=msg.is_edited or False,
        reply_to_id=msg.reply_to_id,
        reply_to=reply_info,
        forwarded_from_chat_id=msg.forwarded_from_chat_id,
        forwarded_from_username=msg.forwarded_from_username,
        files=files_info
    )


async def _broadcast_message_async(chat_id: int, message_data: dict):
    await manager.broadcast(chat_id, message_data)


async def _broadcast_chat_update(chat_id: int, data: dict, member_ids: list[int] = None):
    if member_ids:
        await manager.broadcast_to_users(member_ids, data)
    else:
        await manager.broadcast_global(data)


async def _broadcast_messages_read(chat_id: int, reader_id: int):
    await manager.broadcast(chat_id, {
        "type": "messages_read",
        "chat_id": chat_id,
        "reader_id": reader_id
    })


@router.get("/", response_model=List[MessageRead])
def get_messages(
    chat_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить сообщения в чате (исключая удалённые)"""
    _check_membership(db, chat_id, current_user.id)

    # Ограничиваем максимальный лимит для защиты от DoS
    if limit > 100:
        limit = 100
    if limit < 1:
        limit = 1

    messages = (
        db.query(Message, User.username)
        .join(User, Message.sender_id == User.id)
        .filter(
            Message.chat_id == chat_id,
            Message.is_deleted == False  # Не показываем удалённые сообщения
        )
        .order_by(desc(Message.timestamp))
        .offset(skip)
        .limit(limit)
        .all()
    )

    result = [_msg_to_response(msg, username, db) for msg, username in messages]
    return result[::-1]


@router.post("/", response_model=MessageRead)
def send_message(
    chat_id: int,
    message_data: MessageCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Отправить сообщение в чат (содержимое уже зашифровано на клиенте)"""
    _check_membership(db, chat_id, current_user.id)

    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    # Содержимое уже зашифровано на клиенте (E2E)
    encrypted_content = message_data.content

    message = Message(
        chat_id=chat_id,
        sender_id=current_user.id,
        content=encrypted_content,
        reply_to_id=message_data.reply_to_id
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    # Привязываем файлы к сообщению
    if message_data.file_ids:
        for file_id in message_data.file_ids:
            file = db.query(File).filter(File.id == file_id).first()
            if file and file.sender_id == current_user.id:
                file.message_id = message.id
        db.commit()

    message_response = _msg_to_response(message, current_user.username, db)

    background_tasks.add_task(
        _broadcast_message_async, chat_id, message_response.model_dump(mode='json')
    )

    # Получаем участников чата для адресной рассылки
    member_ids = [m.user_id for m in db.query(UserChat).filter(UserChat.chat_id == chat_id).all()]

    background_tasks.add_task(
        _broadcast_chat_update, chat_id, {
            "type": "chat_updated",
            "chat_id": chat_id,
            "last_message": message_response.content,
            "last_message_time": message_response.timestamp.isoformat(),
            "sender_id": message_response.sender_id,
            "sender_username": current_user.username
        },
        member_ids
    )

    return message_response


@router.put("/read-all")
def mark_all_as_read(
    chat_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Отметить все сообщения в чате как прочитанные"""
    _check_membership(db, chat_id, current_user.id)

    updated = db.query(Message).filter(
        Message.chat_id == chat_id,
        Message.sender_id != current_user.id,
        Message.is_read == False
    ).update({Message.is_read: True})
    db.commit()

    if updated > 0:
        background_tasks.add_task(_broadcast_messages_read, chat_id, current_user.id)

    return {"status": "ok", "marked": updated}


@router.put("/{message_id}", response_model=MessageRead)
def edit_message(
    chat_id: int,
    message_id: int,
    edit_data: MessageEdit,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Редактировать своё сообщение (содержимое уже зашифровано на клиенте)"""
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    if message.chat_id != chat_id:
        raise HTTPException(status_code=400, detail="Message not in this chat")
    if message.sender_id != current_user.id:
        raise HTTPException(status_code=403, detail="Can only edit own messages")

    # Содержимое уже зашифровано на клиенте
    message.content = edit_data.content
    message.is_edited = True
    db.commit()
    db.refresh(message)

    message_response = _msg_to_response(message, current_user.username, db)

    background_tasks.add_task(
        _broadcast_message_async, chat_id, {
            "type": "message_edited",
            **message_response.model_dump(mode='json')
        }
    )

    return message_response


@router.post("/{message_id}/forward", response_model=MessageRead)
def forward_message(
    chat_id: int,
    message_id: int,
    forward_data: MessageForward,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Переслать сообщение в другой чат (содержимое уже зашифровано)"""
    # Проверяем членство в исходном чате
    _check_membership(db, chat_id, current_user.id)
    # Проверяем членство в целевом чате
    _check_membership(db, forward_data.target_chat_id, current_user.id)

    original = db.query(Message).filter(Message.id == message_id).first()
    if not original:
        raise HTTPException(status_code=404, detail="Message not found")

    original_sender = db.query(User).filter(User.id == original.sender_id).first()
    # Содержимое уже зашифровано - просто копируем
    encrypted_content = original.content

    forwarded = Message(
        chat_id=forward_data.target_chat_id,
        sender_id=current_user.id,
        content=encrypted_content,
        forwarded_from_chat_id=chat_id,
        forwarded_from_username=original_sender.username if original_sender else "Unknown"
    )
    db.add(forwarded)
    db.commit()
    db.refresh(forwarded)

    message_response = _msg_to_response(forwarded, current_user.username, db)

    background_tasks.add_task(
        _broadcast_message_async, forward_data.target_chat_id,
        message_response.model_dump(mode='json')
    )

    member_ids = [m.user_id for m in db.query(UserChat).filter(UserChat.chat_id == forward_data.target_chat_id).all()]

    background_tasks.add_task(
        _broadcast_chat_update, forward_data.target_chat_id, {
            "type": "chat_updated",
            "chat_id": forward_data.target_chat_id,
            "last_message": message_response.content,
            "last_message_time": message_response.timestamp.isoformat(),
            "sender_id": message_response.sender_id,
            "sender_username": current_user.username
        },
        member_ids
    )

    return message_response


@router.put("/{message_id}/read")
def mark_as_read(
    chat_id: int,
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Отметить сообщение как прочитанное"""
    # Проверяем membership в чате
    _check_membership(db, chat_id, current_user.id)
    
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    if message.chat_id != chat_id:
        raise HTTPException(status_code=400, detail="Message not in this chat")
    message.is_read = True
    db.commit()
    return {"status": "marked as read"}


@router.delete("/{message_id}")
def delete_message(
    chat_id: int,
    message_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Удалить сообщение (мягкое удаление - сообщение остаётся в базе)"""
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    if message.chat_id != chat_id:
        raise HTTPException(status_code=400, detail="Message not in this chat")
    if message.sender_id != current_user.id:
        raise HTTPException(status_code=403, detail="Can only delete own messages")
    
    # Мягкое удаление - помечаем как удалённое, но не удаляем из базы
    message.is_deleted = True
    db.commit()
    
    # Уведомляем всех участников чата через WebSocket
    background_tasks.add_task(
        _broadcast_message_async, chat_id, {
            "type": "message_deleted",
            "message_id": message_id,
            "chat_id": chat_id
        }
    )
    
    return {"status": "deleted", "message_id": message_id}
