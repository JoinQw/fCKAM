import time
import os
import logging
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from collections import defaultdict
import threading

logger = logging.getLogger(__name__)


class RedisRateLimiter:
    def __init__(self):
        self._store = defaultdict(list)
        self._lock = threading.Lock()
        self._redis = None
        self._init_redis()

    def _init_redis(self):
        redis_url = os.getenv("REDIS_URL")
        if redis_url:
            try:
                import redis as redis_module
                self._redis = redis_module.from_url(redis_url, decode_responses=True)
                self._redis.ping()
                logger.info("Rate limiter connected to Redis")
            except Exception as e:
                logger.warning(f"Redis unavailable, falling back to in-memory: {e}")
                self._redis = None
        else:
            self._redis = None

    def check_rate_limit(self, key: str, max_requests: int, window: int) -> tuple[bool, int]:
        if self._redis:
            return self._check_redis(key, max_requests, window)
        return self._check_memory(key, max_requests, window)

    def _check_redis(self, key: str, max_requests: int, window: int) -> tuple[bool, int]:
        try:
            now = time.time()
            window_start = now - window
            pipe = self._redis.pipeline()
            pipe.zremrangebyscore(key, '-inf', window_start)
            pipe.zcard(key)
            pipe.zadd(key, {str(now): now})
            pipe.expire(key, window)
            _, count, _, _ = pipe.execute()
            remaining = max_requests - int(count) - 1
            if int(count) >= max_requests:
                return False, max(0, remaining)
            return True, max(0, remaining)
        except Exception as e:
            logger.warning(f"Redis rate limit error, falling back: {e}")
            return self._check_memory(key, max_requests, window)

    def _check_memory(self, key: str, max_requests: int, window: int) -> tuple[bool, int]:
        now = time.time()
        with self._lock:
            self._store[key] = [
                t for t in self._store[key] if now - t < window
            ]
            remaining = max_requests - len(self._store[key]) - 1
            if len(self._store[key]) >= max_requests:
                return False, max(0, remaining)
            self._store[key].append(now)
            return True, max(0, remaining)


rate_limiter = RedisRateLimiter()

API_RATE_LIMIT = 100
API_RATE_WINDOW = 60
AUTH_RATE_LIMIT = 5
AUTH_RATE_WINDOW = 300


def check_api_rate_limit(client_ip: str) -> None:
    allowed, remaining = rate_limiter.check_rate_limit(
        f"api:{client_ip}",
        API_RATE_LIMIT,
        API_RATE_WINDOW
    )
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Try again later.",
            headers={"X-RateLimit-Remaining": str(remaining)}
        )


def check_auth_rate_limit(username: str) -> None:
    allowed, remaining = rate_limiter.check_rate_limit(
        f"auth:{username}",
        AUTH_RATE_LIMIT,
        AUTH_RATE_WINDOW
    )
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many login attempts. Account temporarily locked.",
            headers={"X-RateLimit-Remaining": str(remaining)}
        )


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        client_ip = get_client_ip(request)
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(API_RATE_LIMIT)
        return response


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
