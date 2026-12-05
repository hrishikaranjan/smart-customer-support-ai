"""
auth.py

Staff authentication with two roles:
  * agent - tickets, dashboard, conversation history
  * admin - everything an agent can do + knowledge-base management

Passwords are stored as salted PBKDF2-SHA256 hashes (never plain text).
Login returns a signed, expiring token (HMAC-SHA256, standard library only,
so no extra dependency). Customers do not log in: they chat anonymously and
only see their own session.
"""

import os
import json
import time
import hmac
import base64
import hashlib
import secrets
import logging
from dataclasses import dataclass
from typing import Optional

from fastapi import Header, HTTPException
from sqlalchemy.orm import Session

import config
import models

logger = logging.getLogger("smartsupport.auth")

TOKEN_TTL_SECONDS = int(os.getenv("TOKEN_TTL_SECONDS", str(8 * 3600)))
PBKDF2_ITERATIONS = 120_000

_generated_secret: Optional[str] = None


def _secret() -> bytes:
    """Signing key. In production AUTH_SECRET must be set; otherwise a random
    per-process key is used (tokens then stop working after a restart)."""
    global _generated_secret
    value = os.getenv("AUTH_SECRET", "")
    if value:
        return value.encode()
    if config.IS_PRODUCTION:
        if _generated_secret is None:
            _generated_secret = secrets.token_hex(32)
            logger.warning("AUTH_SECRET is not set: using a temporary random key. "
                           "Staff will have to log in again after every restart.")
        return _generated_secret.encode()
    return b"dev-only-secret-change-me"


# ---------------------------------------------------------------- passwords

def hash_password(password: str, salt: Optional[str] = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ITERATIONS)
    return digest.hex(), salt


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    candidate, _ = hash_password(password, salt)
    return hmac.compare_digest(candidate, password_hash)


def authenticate(db: Session, username: str, password: str) -> Optional[models.User]:
    user = db.query(models.User).filter(models.User.username == username.strip()).first()
    if user is None:
        hash_password(password)  # burn similar time so usernames cannot be probed by timing
        return None
    return user if verify_password(password, user.password_hash, user.salt) else None


# ---------------------------------------------------------------- tokens

@dataclass
class TokenUser:
    username: str
    role: str


def create_token(username: str, role: str, ttl: Optional[int] = None) -> str:
    payload = {"sub": username, "role": role, "exp": int(time.time()) + (ttl or TOKEN_TTL_SECONDS)}
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    signature = hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{signature}"


def verify_token(token: str) -> Optional[TokenUser]:
    try:
        body, signature = token.split(".")
        expected = hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload.get("exp", 0) < time.time():
            return None
        return TokenUser(username=payload["sub"], role=payload["role"])
    except Exception:
        return None


# ---------------------------------------------------------------- dependencies

def require_role(*allowed_roles: str):
    """FastAPI dependency factory: 401 when not logged in, 403 when role is wrong."""

    def dependency(authorization: Optional[str] = Header(default=None)) -> TokenUser:
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="Please log in to continue.")
        user = verify_token(authorization[7:].strip())
        if user is None:
            raise HTTPException(status_code=401, detail="Your session has expired. Please log in again.")
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="You do not have permission to do this.")
        return user

    return dependency


require_agent = require_role("agent", "admin")
require_admin = require_role("admin")
