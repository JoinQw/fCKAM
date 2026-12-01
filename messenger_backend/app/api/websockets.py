from fastapi import WebSocket, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import User
from app.core.config import settings
import jwt
from jwt import PyJWTError as JWTError
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[int, list[WebSocket]] = {}
        self.global_connections: dict[int, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, chat_id: int):
        await websocket.accept()
        if chat_id not in self.active_connections:
            self.active_connections[chat_id] = []
        self.active_connections[chat_id].append(websocket)

    def disconnect(self, websocket: WebSocket, chat_id: int):
        if chat_id in self.active_connections:
            self.active_connections[chat_id].remove(websocket)
            if not self.active_connections[chat_id]:
                del self.active_connections[chat_id]

    async def broadcast(self, chat_id: int, message: dict):
        if chat_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[chat_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.append(connection)
            for ws in disconnected:
                self.disconnect(ws, chat_id)

    async def connect_global(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.global_connections:
            self.global_connections[user_id] = []
        self.global_connections[user_id].append(websocket)

    def disconnect_global(self, websocket: WebSocket, user_id: int = None):
        if user_id is not None and user_id in self.global_connections:
            if websocket in self.global_connections[user_id]:
                self.global_connections[user_id].remove(websocket)
            if not self.global_connections[user_id]:
                del self.global_connections[user_id]
        else:
            for uid in list(self.global_connections.keys()):
                if websocket in self.global_connections[uid]:
                    self.global_connections[uid].remove(websocket)

    async def broadcast_global(self, message: dict):
        for user_id, connections in list(self.global_connections.items()):
            disconnected = []
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.append(connection)
            for ws in disconnected:
                self.disconnect_global(ws, user_id)

    async def broadcast_to_user(self, user_id: int, message: dict):
        if user_id in self.global_connections:
            disconnected = []
            for connection in self.global_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.append(connection)
            for ws in disconnected:
                self.disconnect_global(ws, user_id)

    async def broadcast_to_users(self, user_ids: list[int], message: dict):
        for uid in user_ids:
            await self.broadcast_to_user(uid, message)

manager = ConnectionManager()

async def get_current_user_ws(websocket: WebSocket, db: Session):
    """Аутентификация пользователя для WebSocket подключений через subprotocol или query param"""

    token = None
    subprotocols = websocket.headers.get("sec-websocket-protocol", "")
    for sp in subprotocols.split(","):
        sp = sp.strip()
        if sp.startswith("Bearer "):
            token = sp[7:]
            break
    if not token:
        token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return None
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"verify_exp": True})
        user_id = int(payload.get("sub"))
        jti = payload.get("jti")
        
        if user_id is None or jti is None:
            await websocket.close(code=1008)
            return None
        
        from app.models import Session as SessionModel
        session = db.query(SessionModel).filter(
            SessionModel.token_jti == jti,
            SessionModel.is_active == True,
            SessionModel.user_id == user_id,
            SessionModel.expires_at > datetime.now(timezone.utc)
        ).first()
        
        if not session:
            await websocket.close(code=1008)
            return None
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            await websocket.close(code=1008)
            return None
        
        return user
        
    except JWTError:
        await websocket.close(code=1008)
        return None
    except Exception as e:
        await websocket.close(code=1011)
        return None