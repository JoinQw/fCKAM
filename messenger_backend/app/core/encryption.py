"""
Модуль шифрования сообщений (AES через Fernet).
Fernet использует AES-128-CBC + HMAC-SHA256 для шифрования и проверки целостности.
Ключ шифрования генерируется из SECRET_KEY с помощью PBKDF2.

ВНИМАНИЕ: Это серверное шифрование для защиты данных на сервере.
Для настоящего E2E шифрования используйте client-side encryption (Web Crypto API).
"""
import base64
import hashlib
import os
from cryptography.fernet import Fernet, InvalidToken
from app.core.config import settings


def _get_fernet_key() -> bytes:
    """Генерирует 32-байтный ключ из SECRET_KEY через PBKDF2, затем кодирует в base64 для Fernet."""
    salt = os.environ.get("ENCRYPTION_SALT")
    if not salt:
        salt = settings.SECRET_KEY[:16].encode()
    else:
        salt = salt.encode()
    key = hashlib.pbkdf2_hmac(
        'sha256',
        settings.SECRET_KEY.encode('utf-8'),
        salt,
        600000
    )
    return base64.urlsafe_b64encode(key)


_fernet = Fernet(_get_fernet_key())


def encrypt_message(plaintext: str) -> str:
    """Шифрует текст сообщения. Возвращает зашифрованную строку (base64)."""
    return _fernet.encrypt(plaintext.encode('utf-8')).decode('utf-8')


def decrypt_message(ciphertext: str) -> str | None:
    """
    Расшифровывает текст сообщения.
    Возвращает None при ошибке расшифровки (не ciphertext!).
    """
    try:
        return _fernet.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
    except InvalidToken:
        # Токен недействителен — возвращаем None
        return None
    except Exception:
        # Другие ошибки — возвращаем None
        return None
