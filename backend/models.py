"""
models.py

SQLAlchemy ORM models.

All timestamps are stored as UTC and returned as timezone-aware datetimes
(see UTCDateTime), so the API sends ISO strings ending in "Z" and the browser
shows correct local times. (SQLite itself drops timezone information.)
"""

from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.types import TypeDecorator

from database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """DateTime column that always round-trips as timezone-aware UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc)


class User(Base):
    """Staff account. role = 'agent' (tickets, dashboard) or 'admin' (+ knowledge base)."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    salt = Column(String, nullable=False)
    role = Column(String, nullable=False, default="agent")
    created_at = Column(UTCDateTime, default=utcnow)


class Message(Base):
    """One chat turn (user or assistant) inside a session."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    role = Column(String, nullable=False)           # "user" | "assistant"
    content = Column(Text, nullable=False)
    sentiment = Column(String, nullable=True)       # user messages only
    response_ms = Column(Integer, nullable=True)    # assistant messages only
    meta_json = Column(Text, nullable=True)         # {"cards": [...], "sources": [...]}
    created_at = Column(UTCDateTime, default=utcnow, index=True)


class Ticket(Base):
    """A support ticket (created by the AI agent, a customer form, or staff)."""

    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String, unique=True, index=True, nullable=False)
    session_id = Column(String, index=True, nullable=False)
    subject = Column(String, nullable=True)
    issue = Column(Text, nullable=False)
    customer_name = Column(String, nullable=True)
    customer_email = Column(String, nullable=True)
    order_id = Column(String, nullable=True)
    sentiment = Column(String, nullable=False, default="neutral")
    priority = Column(String, nullable=False, default="Medium")   # Low | Medium | High
    status = Column(String, nullable=False, default="Open")       # Open | In Progress | Pending | Resolved
    source = Column(String, nullable=True)                        # ai_agent | customer_form | staff
    summary = Column(Text, nullable=True)
    created_at = Column(UTCDateTime, default=utcnow, index=True)
    updated_at = Column(UTCDateTime, default=utcnow)


class TicketEvent(Base):
    """Ticket history: creation, status/priority changes, notes."""

    __tablename__ = "ticket_events"

    id = Column(Integer, primary_key=True)
    ticket_id = Column(String, index=True, nullable=False)
    event_type = Column(String, nullable=False)   # created | status_changed | priority_changed | note | updated
    actor = Column(String, nullable=False)
    detail = Column(Text, nullable=False)
    internal = Column(Boolean, nullable=False, default=False)  # internal events are hidden from customers
    created_at = Column(UTCDateTime, default=utcnow)


class KBEntry(Base):
    """An FAQ entry managed from the admin UI and indexed for RAG."""

    __tablename__ = "kb_entries"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)        # the question
    content = Column(Text, nullable=False)        # the answer
    category = Column(String, nullable=True)
    updated_by = Column(String, nullable=True)
    created_at = Column(UTCDateTime, default=utcnow)
    updated_at = Column(UTCDateTime, default=utcnow)


class AppSetting(Base):
    """Tiny key/value table (used to remember that the FAQ seed already ran)."""

    __tablename__ = "app_settings"

    key = Column(String, primary_key=True)
    value = Column(String, nullable=False)
