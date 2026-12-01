from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, Request, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models import User, UserChat
from app.api.websockets import manager, get_current_user_ws
from app.api.endpoints import auth, sessions, users, chats, messages, keys, files
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response
import logging
import traceback

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Messenger API")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Validation error for {request.url.path}: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={"detail": "Некорректные данные. Проверьте введённые значения."}
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"HTTP {exc.status_code} on {request.url.path}: {exc.detail}")
    if exc.status_code in (401, 403):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": "Произошла ошибка. Попробуйте позже."}
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error for {request.url.path}: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера."}
    )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response


def parse_origins(origins_str: str) -> list[str]:
    if not origins_str:
        return ["http://localhost:80", "http://localhost:5173"]
    return [o.strip() for o in origins_str.split(",") if o.strip()]

allowed_origins = parse_origins(getattr(settings, "ALLOWED_ORIGINS", ""))

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-API-Key"],
)


@app.websocket("/ws/{chat_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    chat_id: int,
    db: Session = Depends(get_db)
):
    user = await get_current_user_ws(websocket, db)
    if not user:
        return
    membership = db.query(UserChat).filter(
        UserChat.chat_id == chat_id,
        UserChat.user_id == user.id
    ).first()
    if not membership:
        await websocket.close(code=1003)
        return
    await manager.connect(websocket, chat_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, chat_id)


@app.websocket("/ws-global")
async def websocket_global_endpoint(
    websocket: WebSocket,
    db: Session = Depends(get_db)
):
    user = await get_current_user_ws(websocket, db)
    if not user:
        return
    await manager.connect_global(websocket, user.id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_global(websocket, user.id)


app.include_router(auth.router, prefix="/api")
app.include_router(sessions.router, prefix="/api")
app.include_router(users.router)
app.include_router(chats.router)
app.include_router(messages.router)
app.include_router(keys.router)
app.include_router(files.router, prefix="/api")
