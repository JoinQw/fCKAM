import logging
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


def send_email_via_service(to_email: str, subject: str, body: str) -> bool:
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.post(
                f"{settings.EMAIL_SERVICE_URL}/send-email",
                headers={"X-API-Key": settings.EMAIL_SERVICE_API_KEY},
                json={"to_email": to_email, "subject": subject, "body": body},
            )
        if resp.status_code == 200:
            logger.info(f"Email sent to {to_email} via email_service")
            return True
        else:
            logger.error(f"Email service returned {resp.status_code}: {resp.text}")
            return False
    except httpx.RequestError as e:
        logger.error(f"Failed to reach email_service: {e}")
        return False
