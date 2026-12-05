"""
sentiment.py

Classifies a customer message as positive / neutral / frustrated / angry
using one small Gemini call (no extra ML dependency).

Behaviour worth knowing:
  * Results are cached per message text, so repeated messages cost nothing.
  * Sentiment is a "nice to have": if the call fails we log a warning and use
    "neutral" so the chat still works. (The failure is visible in the logs.)
"""

import logging

import gemini_client

logger = logging.getLogger("smartsupport.sentiment")

VALID_LABELS = {"positive", "neutral", "frustrated", "angry"}

PROMPT = """Classify the sentiment of this customer support message into exactly
one word from: positive, neutral, frustrated, angry.

- angry: hostility, shouting, insults, threats to leave or report.
- frustrated: repeated complaints, "still not fixed", visible annoyance.
- positive: thanks, satisfaction, compliments.
- neutral: plain questions or statements.

Reply with ONLY that single word.

Message: "{message}"
"""

_cache: dict[str, str] = {}
_CACHE_LIMIT = 500


def analyze_sentiment(message: str) -> str:
    key = " ".join(message.lower().split())
    if key in _cache:
        return _cache[key]
    try:
        client = gemini_client.get_client()
        response = gemini_client.call_with_retry(
            lambda: client.models.generate_content(
                model=gemini_client.CHAT_MODEL,
                contents=PROMPT.format(message=message[:1000]),
                config=gemini_client.generation_config(temperature=0),
            ),
            attempts=1,
            label="sentiment",
        )
        words = (response.text or "").strip().lower().strip(".").split()
        label = words[0] if words else "neutral"
        if label not in VALID_LABELS:
            label = "neutral"
    except Exception as exc:  # noqa: BLE001
        logger.warning("Sentiment unavailable, using 'neutral': %s", exc)
        return "neutral"

    if len(_cache) >= _CACHE_LIMIT:
        _cache.clear()
    _cache[key] = label
    return label
