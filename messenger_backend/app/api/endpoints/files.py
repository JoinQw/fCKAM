import os
import uuid
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Path
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List

from app.core.config import settings
from app.core.database import get_db
from app.models.file import File as FileModel
from app.models.user import User
from app.schemas.file import FileUploadResponse
from app.api.dependencies import get_current_user

router = APIRouter()

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "image/svg+xml",
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/plain",
    "application/zip",
    "application/x-zip-compressed",
    "application/x-rar-compressed",
    "application/x-7z-compressed",
    "application/gzip",
    "audio/mpeg",
    "audio/wav",
    "audio/ogg",
    "audio/flac",
    "video/mp4",
    "video/webm",
    "video/x-matroska",
}

ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".txt",
    ".zip", ".rar", ".7z", ".tar", ".gz",
    ".mp3", ".wav", ".ogg", ".flac",
    ".mp4", ".webm", ".mkv",
}

BLOCKED_EXTENSIONS = {
    ".exe", ".bat", ".sh", ".js", ".scr", ".cmd", ".vbs", ".ps1",
    ".com", ".pif", ".hta", ".dll", ".msi", ".jar", ".class",
}

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "uploads", "files")


def validate_file(filename: str, content_type: str, size: int):
    if size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 50 MB.")

    ext = os.path.splitext(filename)[1].lower()
    if ext in BLOCKED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="This file type is not allowed.")

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="File extension not allowed.")

    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=400, detail="File type not allowed.")

    return True


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    content = await file.read()
    size = len(content)

    validate_file(file.filename, file.content_type, size)

    ext = os.path.splitext(file.filename)[1].lower()
    unique_filename = f"{uuid.uuid4()}{ext}"
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filepath = os.path.join(UPLOAD_DIR, unique_filename)

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(content)

    db_file = FileModel(
        filename=file.filename,
        file_type=file.content_type,
        file_size=size,
        storage_path=filepath,
        sender_id=current_user.id,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    return db_file


@router.get("/{file_id}/download")
async def download_file(
    file_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    if not os.path.exists(file.storage_path):
        raise HTTPException(status_code=404, detail="File not found on disk")

    async def iter_file():
        async with aiofiles.open(file.storage_path, "rb") as f:
            while True:
                chunk = await f.read(8192)
                if not chunk:
                    break
                yield chunk

    ascii_filename = file.filename.encode('ascii', 'ignore').decode('ascii') or 'file'
    return StreamingResponse(
        iter_file(),
        media_type=file.file_type,
        headers={
            "Content-Disposition": f"attachment; filename={ascii_filename}",
            "Content-Length": str(file.file_size),
        }
    )


@router.delete("/{file_id}")
async def delete_file(
    file_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    if file.sender_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this file")

    if os.path.exists(file.storage_path):
        os.remove(file.storage_path)

    db.delete(file)
    db.commit()

    return {"message": "File deleted successfully"}