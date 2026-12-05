"""
gemini_client.py

The ONLY place that creates the Gemini client and calls it with retries.

Why this module exists (root causes found in the audit):
  * No timeouts   -> a slow Gemini call could hang a request for minutes.
  * No 429 / 503 handling -> every quota or overload error became a vague 502.
  * Raw exception text was shown to users (and could leak internals).

Everything here converts SDK errors into GeminiError, which carries a safe,
user-friendly message and the HTTP status the API should return.
"""

import os
import time
import logging
import threading
from typing import Callable, Optional, TypeVar

from google import genai
from google.genai import types

try:  # google-genai exposes errors.APIError (with .code); guard for SDK changes
    from google.genai import errors as genai_errors
except Exception:  # pragma: no cover
    genai_errors = None

logger = logging.getLogger("smartsupport.gemini")

T = TypeVar("T")

CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))
MAX_ATTEMPTS = int(os.getenv("GEMINI_MAX_ATTEMPTS", "3"))

_client: Optional[genai.Client] = None
_client_lock = threading.Lock()


class GeminiError(Exception):
    """A Gemini failure with a message that is safe to show to end users."""

    def __init__(self, user_message: str, http_status: int = 502, retryable: bool = False):
        super().__init__(user_message)
        self.user_message = user_message
        self.http_status = http_status
        self.retryable = retryable


def is_configured() -> bool:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return bool(key) and key != "your_key_here"


def get_client() -> genai.Client:
    """Create the shared Gemini client once (with a request timeout)."""
    global _client
    if not is_configured():
        raise GeminiError(
            "The AI service is not configured on the server (GEMINI_API_KEY is missing).",
            http_status=500,
        )
    with _client_lock:
        if _client is None:
            _client = genai.Client(
                api_key=os.getenv("GEMINI_API_KEY").strip(),
                http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000),  # milliseconds
            )
        return _client


def generation_config(**kwargs) -> types.GenerateContentConfig:
    """GenerateContentConfig with 'thinking' switched off for Gemini 2.5 Flash.

    gemini-2.5-flash "thinks" before answering by default, which adds seconds
    of latency to every call. For short support answers this is not needed.
    Set GEMINI_THINKING_BUDGET to a positive number to turn it back on.
    """
    if "2.5-flash" in CHAT_MODEL:
        budget = int(os.getenv("GEMINI_THINKING_BUDGET", "0"))
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=budget)
    return types.GenerateContentConfig(**kwargs)


def classify_error(exc: Exception) -> GeminiError:
    """Map any SDK/network exception to a GeminiError with a safe message."""
    if isinstance(exc, GeminiError):
        return exc

    code = getattr(exc, "code", None)
    name = exc.__class__.__name__.lower()
    text = str(exc).lower()

    if code == 429 or "resource_exhausted" in text or "quota" in text:
        return GeminiError(
            "The AI assistant is receiving too many requests right now. "
            "Please wait a few seconds and try again.", 429, retryable=True)
    if code in (500, 502, 503, 504) or "unavailable" in text or "overloaded" in text:
        return GeminiError(
            "The AI service is temporarily unavailable. Please try again shortly.", 503, retryable=True)
    if "timeout" in name or "timed out" in text or "deadline" in text:
        return GeminiError(
            "The AI took too long to respond. Please try again.", 504, retryable=True)
    if code in (401, 403) or "api key" in text or "api_key" in text or "permission" in text:
        return GeminiError(
            "The AI service rejected the server's credentials. "
            "The administrator needs to check GEMINI_API_KEY.", 500)
    if code == 404 or "not found" in text:
        return GeminiError(
            "The configured Gemini model was not found. "
            "The administrator needs to check GEMINI_CHAT_MODEL.", 500)
    return GeminiError("The AI service returned an unexpected error. Please try again.", 502)


def call_with_retry(fn: Callable[[], T], *, attempts: Optional[int] = None, label: str = "gemini") -> T:
    """Run fn(); retry only on rate-limit / overload / timeout with short backoff.

    Never hides a failure: after the last attempt the classified GeminiError is raised.
    """
    attempts = attempts or MAX_ATTEMPTS
    for attempt in range(1, attempts + 1):
        started = time.perf_counter()
        try:
            result = fn()
            logger.info("%s ok in %.0f ms (attempt %d)", label, (time.perf_counter() - started) * 1000, attempt)
            return result
        except Exception as exc:  # noqa: BLE001 - classified below
            gemini_error = classify_error(exc)
            logger.warning("%s failed (attempt %d/%d): %s | raw: %s",
                           label, attempt, attempts, gemini_error.user_message, repr(exc)[:300])
            if gemini_error.retryable and attempt < attempts:
                time.sleep(1.5 * attempt)
                continue
            raise gemini_error from exc
    raise GeminiError("The AI service could not be reached.", 503)  # pragma: no cover
