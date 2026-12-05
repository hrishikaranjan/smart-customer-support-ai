"""
ratelimit.py

Tiny in-memory sliding-window rate limiter (per process). Good enough to
stop accidental spam and brute-force login attempts on a single Render
instance. With several server instances you would use Redis instead.
"""

import time
from collections import defaultdict, deque

from fastapi import HTTPException

_hits: dict[str, deque] = defaultdict(deque)


def check_rate_limit(key: str, limit: int, window_seconds: int = 60,
                     message: str = "Too many requests. Please wait a moment and try again.") -> None:
    now = time.monotonic()
    bucket = _hits[key]
    while bucket and now - bucket[0] > window_seconds:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(status_code=429, detail=message, headers={"Retry-After": str(window_seconds)})
    bucket.append(now)


def reset() -> None:
    _hits.clear()


def client_ip(request) -> str:
    """Best-effort client IP (Render/Vercel proxies put the real IP in X-Forwarded-For)."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
