import secrets
from datetime import datetime, timedelta, timezone

def generate_email_token() -> str:
    """Генерирует криптостойкий токен для подтверждения email."""
    return secrets.token_urlsafe(32)

def generate_email_code() -> str:
    """Генерирует 6-значный код для подтверждения email."""
    return str(secrets.randbelow(900000) + 100000)

def get_token_expiry(hours: int = 24) -> datetime:
    """Возвращает дату истечения токена (по умолчанию через 24 часа)."""
    return datetime.now(timezone.utc) + timedelta(hours=hours)