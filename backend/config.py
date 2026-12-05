"""
config.py

Central place for environment-driven settings. Importing this module also
loads backend/.env (if present), so every other module can simply import
config first and rely on os.getenv() afterwards.
"""

import os
from dotenv import load_dotenv

load_dotenv()

APP_ENV = os.getenv("APP_ENV", "development").lower()
IS_PRODUCTION = APP_ENV == "production"


def _split_csv(value: str) -> list[str]:
    """'a, b/ ,c' -> ['a', 'b', 'c'] (trailing slashes removed, blanks skipped)."""
    return [item.strip().rstrip("/") for item in value.split(",") if item.strip()]


def allowed_origins() -> list[str]:
    """Browser origins allowed to call this API (CORS).

    Production: set ALLOWED_ORIGINS=https://your-app.vercel.app (comma separated
    for several). FRONTEND_ORIGIN is still read for backward compatibility.
    Development: localhost Vite URLs are always added.
    """
    origins = _split_csv(os.getenv("ALLOWED_ORIGINS", ""))
    origins += _split_csv(os.getenv("FRONTEND_ORIGIN", ""))
    if not IS_PRODUCTION:
        origins += ["http://localhost:5173", "http://127.0.0.1:5173"]
    return sorted(set(origins))


# Optional regex so Vercel preview URLs work, e.g. https://.*-yourteam\.vercel\.app
ALLOWED_ORIGIN_REGEX = os.getenv("ALLOWED_ORIGIN_REGEX") or None

CHAT_RATE_LIMIT_PER_MIN = int(os.getenv("CHAT_RATE_LIMIT_PER_MIN", "20"))
LOGIN_RATE_LIMIT_PER_MIN = int(os.getenv("LOGIN_RATE_LIMIT_PER_MIN", "10"))
PUBLIC_RATE_LIMIT_PER_MIN = int(os.getenv("PUBLIC_RATE_LIMIT_PER_MIN", "30"))
