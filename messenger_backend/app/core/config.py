from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    DEBUG: bool = False

    ALLOWED_ORIGINS: str = "http://localhost:80,http://localhost:5173"
    FRONTEND_URL: str = "http://localhost:80"

    SMTP_HOST: str = ""
    SMTP_PORT: int = 465
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@messenger.com"
    EMAIL_SERVICE_URL: str = "http://email_service:8001"
    EMAIL_SERVICE_API_KEY: str = ""

    ENCRYPTION_SALT: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()