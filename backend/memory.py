"""
memory.py

Session-based conversation memory stored in the database.

Messages are always ordered by their auto-increment id, never by timestamp:
timestamps can tie, ids cannot (this was a real ordering bug in v1).
"""

import json
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

import models

MAX_HISTORY_MESSAGES = 12  # how many recent turns are sent to Gemini


def add_message(db: Session, session_id: str, role: str, content: str,
                sentiment: Optional[str] = None, meta: Optional[dict] = None,
                response_ms: Optional[int] = None) -> models.Message:
    message = models.Message(
        session_id=session_id, role=role, content=content, sentiment=sentiment,
        meta_json=json.dumps(meta) if meta else None, response_ms=response_ms,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def delete_message(db: Session, message_id: int) -> None:
    """Remove a message (used when the AI failed, so a retry does not duplicate it)."""
    db.rollback()
    db.query(models.Message).filter(models.Message.id == message_id).delete()
    db.commit()


def message_meta(message: models.Message) -> dict:
    if not message.meta_json:
        return {}
    try:
        return json.loads(message.meta_json)
    except ValueError:
        return {}


def get_recent_history(db: Session, session_id: str, limit: int = MAX_HISTORY_MESSAGES) -> List[models.Message]:
    """Most recent messages of a session, oldest first."""
    rows = (
        db.query(models.Message)
        .filter(models.Message.session_id == session_id)
        .order_by(models.Message.id.desc())
        .limit(limit)
        .all()
    )
    return list(reversed(rows))


def get_session_messages(db: Session, session_id: str, limit: int = 500) -> List[models.Message]:
    return get_recent_history(db, session_id, limit=limit)


def recent_user_sentiments(db: Session, session_id: str, n: int = 2) -> List[str]:
    """Sentiment labels of the customer's last n messages, newest first."""
    rows = (
        db.query(models.Message.sentiment)
        .filter(models.Message.session_id == session_id, models.Message.role == "user")
        .order_by(models.Message.id.desc())
        .limit(n)
        .all()
    )
    return [row[0] for row in rows if row[0]]


def conversation_summaries(db: Session, session_ids: Optional[List[str]] = None, limit: int = 100) -> List[dict]:
    """One row per session: counts, first/last time, last customer message, last sentiment."""
    query = db.query(
        models.Message.session_id,
        func.count(models.Message.id).label("message_count"),
        func.min(models.Message.created_at).label("started_at"),
        func.max(models.Message.created_at).label("last_message_at"),
        func.max(models.Message.id).label("last_id"),
    ).group_by(models.Message.session_id)
    if session_ids is not None:
        query = query.filter(models.Message.session_id.in_(session_ids))
    rows = query.order_by(func.max(models.Message.id).desc()).limit(limit).all()

    summaries = []
    for row in rows:
        last_user = (
            db.query(models.Message)
            .filter(models.Message.session_id == row.session_id, models.Message.role == "user")
            .order_by(models.Message.id.desc())
            .first()
        )
        summaries.append({
            "session_id": row.session_id,
            "message_count": row.message_count,
            "started_at": row.started_at,
            "last_message_at": row.last_message_at,
            "preview": (last_user.content[:90] if last_user else ""),
            "last_sentiment": last_user.sentiment if last_user else None,
        })
    return summaries
