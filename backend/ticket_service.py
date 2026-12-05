"""
ticket_service.py

All ticket business logic in one place, so the AI agent, the customer form
and the staff UI create and change tickets in exactly the same way.

  * Sequential ticket IDs (TKT-10001, TKT-10002, ...) taken from the database
    id - no random numbers, so collisions are impossible (v1 bug).
  * Every change writes a TicketEvent -> the "ticket history" in the UI.
"""

import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

import models
from models import utcnow

STATUSES = ("Open", "In Progress", "Pending", "Resolved")
PRIORITIES = ("Low", "Medium", "High")
SENTIMENTS = ("positive", "neutral", "frustrated", "angry")


def _add_event(db: Session, ticket_id: str, event_type: str, actor: str, detail: str,
               internal: bool = False) -> None:
    db.add(models.TicketEvent(ticket_id=ticket_id, event_type=event_type, actor=actor,
                              detail=detail, internal=internal))


def create_ticket(db: Session, *, session_id: str, issue: str, subject: Optional[str] = None,
                  priority: str = "Medium", sentiment: str = "neutral",
                  customer_name: Optional[str] = None, customer_email: Optional[str] = None,
                  order_id: Optional[str] = None, source: str = "staff", actor: str = "system",
                  summary: Optional[str] = None) -> models.Ticket:
    """Create a ticket (+ its 'created' history event). Rolls back on any error."""
    priority = priority if priority in PRIORITIES else "Medium"
    sentiment = sentiment if sentiment in SENTIMENTS else "neutral"
    issue = issue.strip()
    subject = (subject or issue).strip()[:120]

    ticket = models.Ticket(
        ticket_id=f"TMP-{uuid.uuid4().hex}",  # replaced below once the numeric id is known
        session_id=session_id, subject=subject, issue=issue,
        customer_name=customer_name, customer_email=customer_email, order_id=order_id,
        sentiment=sentiment, priority=priority, status="Open", source=source, summary=summary,
    )
    try:
        db.add(ticket)
        db.flush()  # assigns ticket.id without committing
        ticket.ticket_id = f"TKT-{10000 + ticket.id}"
        _add_event(db, ticket.ticket_id, "created", actor,
                   f"Ticket created via {source.replace('_', ' ')} with {priority} priority.")
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(ticket)
    return ticket


def get_open_ticket_for_session(db: Session, session_id: str) -> Optional[models.Ticket]:
    """The newest unresolved ticket of a chat session (used to avoid duplicates)."""
    return (
        db.query(models.Ticket)
        .filter(models.Ticket.session_id == session_id, models.Ticket.status != "Resolved")
        .order_by(models.Ticket.id.desc())
        .first()
    )


def get_ticket(db: Session, ticket_id: str) -> Optional[models.Ticket]:
    return db.query(models.Ticket).filter(models.Ticket.ticket_id == ticket_id.strip().upper()).first()


def update_ticket(db: Session, ticket: models.Ticket, actor: str, *, status: Optional[str] = None,
                  priority: Optional[str] = None, customer_name: Optional[str] = None,
                  customer_email: Optional[str] = None) -> List[str]:
    """Apply changes and record one history event per real change. Returns the change list."""
    changes: List[str] = []
    try:
        if status is not None and status != ticket.status:
            if status not in STATUSES:
                raise ValueError(f"Invalid status '{status}'.")
            changes.append(f"Status: {ticket.status} -> {status}")
            _add_event(db, ticket.ticket_id, "status_changed", actor, f"Status changed from {ticket.status} to {status}.")
            ticket.status = status
        if priority is not None and priority != ticket.priority:
            if priority not in PRIORITIES:
                raise ValueError(f"Invalid priority '{priority}'.")
            changes.append(f"Priority: {ticket.priority} -> {priority}")
            _add_event(db, ticket.ticket_id, "priority_changed", actor, f"Priority changed from {ticket.priority} to {priority}.")
            ticket.priority = priority
        if customer_name is not None and customer_name != ticket.customer_name:
            changes.append("Customer name updated")
            _add_event(db, ticket.ticket_id, "updated", actor, "Customer name updated.", internal=True)
            ticket.customer_name = customer_name
        if customer_email is not None and customer_email != ticket.customer_email:
            changes.append("Customer email updated")
            _add_event(db, ticket.ticket_id, "updated", actor, "Customer email updated.", internal=True)
            ticket.customer_email = customer_email
        if changes:
            ticket.updated_at = utcnow()
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(ticket)
    return changes


def add_note(db: Session, ticket: models.Ticket, actor: str, text: str, internal: bool = True) -> models.TicketEvent:
    event = models.TicketEvent(ticket_id=ticket.ticket_id, event_type="note", actor=actor,
                               detail=text.strip(), internal=internal)
    db.add(event)
    ticket.updated_at = utcnow()
    db.commit()
    db.refresh(event)
    return event


def set_summary(db: Session, ticket: models.Ticket, summary: str) -> None:
    ticket.summary = summary
    _add_event(db, ticket.ticket_id, "updated", "ai", "AI conversation summary added.", internal=True)
    db.commit()


def list_events(db: Session, ticket_id: str, include_internal: bool = True) -> List[models.TicketEvent]:
    query = db.query(models.TicketEvent).filter(models.TicketEvent.ticket_id == ticket_id)
    if not include_internal:
        query = query.filter(models.TicketEvent.internal == False)  # noqa: E712 (SQLAlchemy needs ==)
    return query.order_by(models.TicketEvent.id.asc()).all()
