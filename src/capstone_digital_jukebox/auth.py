import hashlib
import hmac
import os
import time

from dotenv import load_dotenv

load_dotenv()

# Real key comes from .env
SECRET_KEY = os.getenv("JUKEBOX_SECRET_KEY", "dev-only-not-secret")
TOKEN_LIFETIME_SECONDS = 12 * 60 * 60  # 12 hours


def _sign(payload: str) -> str:
    return hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def make_token(user_id: int, now: float | None = None) -> str:
    """Make a signed login token for a user"""
    now = time.time() if now is None else now
    payload = f"{user_id}.{int(now + TOKEN_LIFETIME_SECONDS)}"
    return f"{payload}.{_sign(payload)}"


def read_token(token: str, now: float | None = None) -> int | None:
    """Give back the user_id inside a token, or None if it's fake, broken or expired"""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    user_id, expires, signature = parts
    if not hmac.compare_digest(signature, _sign(f"{user_id}.{expires}")):
        return None
    if not (user_id.isdigit() and expires.isdigit()):
        return None
    now = time.time() if now is None else now
    if int(expires) < now:
        return None
    return int(user_id)
