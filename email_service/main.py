import smtplib
from email.message import EmailMessage
from fastapi import FastAPI, HTTPException, Request, Depends
from pydantic import BaseModel, EmailStr
import os
import logging
from collections import defaultdict
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Email Service")

# Безопасность: API key для авторизации запросов
API_KEY = os.getenv("EMAIL_SERVICE_API_KEY", "")
if not API_KEY:
    raise RuntimeError("EMAIL_SERVICE_API_KEY environment variable is required")

# Rate limiting: максимум 10 писем в минуту на один IP
rate_limit_store = defaultdict(list)
RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW = 60  # секунд

def check_rate_limit(client_ip: str):
    now = time.time()
    # Удаляем старые запросы
    rate_limit_store[client_ip] = [
        t for t in rate_limit_store[client_ip] if now - t < RATE_LIMIT_WINDOW
    ]
    if len(rate_limit_store[client_ip]) >= RATE_LIMIT_MAX:
        raise HTTPException(status_code=429, detail="Too many requests. Try again later.")
    rate_limit_store[client_ip].append(now)

def verify_api_key(request: Request):
    api_key = request.headers.get("X-API-Key", "")
    if not api_key or api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

class EmailRequest(BaseModel):
    to_email: EmailStr
    subject: str
    body: str

@app.post("/send-email")
async def send_email(
    req: EmailRequest,
    request: Request,
    _: None = Depends(verify_api_key)
):
    # Rate limiting
    client_ip = request.client.host
    check_rate_limit(client_ip)
    
    # Валидация размера тела письма (макс 10KB)
    if len(req.body) > 10000:
        raise HTTPException(status_code=400, detail="Email body too large (max 10KB)")
    
    # SMTP credentials без fallback на реальные значения
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", 465))
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    email_from = os.getenv("EMAIL_FROM")
    
    if not all([smtp_host, smtp_user, smtp_password, email_from]):
        raise HTTPException(status_code=500, detail="Email service not configured")

    msg = EmailMessage()
    msg["Subject"] = req.subject
    msg["From"] = email_from
    msg["To"] = req.to_email
    msg.set_content(req.body)

    try:
        with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as server:
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        logger.info(f"Email sent to {req.to_email}")
        return {"status": "ok", "detail": "Email sent"}
    except Exception as e:
        logger.error(f"SMTP error: {e}")
        raise HTTPException(status_code=500, detail="Failed to send email")
