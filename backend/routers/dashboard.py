"""Dashboard numbers. Every value is computed from the database on each request."""

from datetime import timedelta
from typing import Iterable, List, Tuple

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

import auth
import database
import memory
import models
import ticket_service
from schemas import DashboardOverview, DashboardStats, DistributionItem, RecentActivity, TicketResponse

router = APIRouter(tags=["dashboard"])


def _distribution(rows: Iterable[Tuple[str, int]], labels: Iterable[str]) -> List[DistributionItem]:
    """Counts per label, with 0 for labels that have no rows (so charts always show every label)."""
    counts = {label: 0 for label in labels}
    for label, count in rows:
        if label in counts:
            counts[label] = count
    return [DistributionItem(label=label, count=count) for label, count in counts.items()]


def _ticket_counts(db: Session, column) -> List[Tuple[str, int]]:
    return db.query(column, func.count(models.Ticket.id)).group_by(column).all()


def _session_count(db: Session, *filters) -> int:
    query = db.query(func.count(func.distinct(models.Message.session_id)))
    for condition in filters:
        query = query.filter(condition)
    return query.scalar() or 0


@router.get("/dashboard/overview", response_model=DashboardOverview)
def dashboard_overview(db: Session = Depends(database.get_db), _user=Depends(auth.require_agent)):
    status_rows = _ticket_counts(db, models.Ticket.status)
    status_counts = dict(status_rows)
    last_hour = models.utcnow() - timedelta(hours=1)

    sentiment_rows = (
        db.query(models.Message.sentiment, func.count(models.Message.id))
        .filter(models.Message.role == "user", models.Message.sentiment.isnot(None))
        .group_by(models.Message.sentiment).all()
    )
    average = (
        db.query(func.avg(models.Message.response_ms))
        .filter(models.Message.role == "assistant", models.Message.response_ms.isnot(None)).scalar()
    )
    recent_tickets = db.query(models.Ticket).order_by(models.Ticket.id.desc()).limit(6).all()

    return DashboardOverview(
        total_tickets=sum(status_counts.values()),
        open_tickets=status_counts.get("Open", 0),
        in_progress_tickets=status_counts.get("In Progress", 0),
        pending_tickets=status_counts.get("Pending", 0),
        resolved_tickets=status_counts.get("Resolved", 0),
        total_conversations=_session_count(db),
        active_conversations=_session_count(db, models.Message.created_at >= last_hour),
        frustrated_customers=_session_count(db, models.Message.sentiment.in_(["frustrated", "angry"])),
        avg_response_ms=int(average) if average is not None else None,
        priority_distribution=_distribution(_ticket_counts(db, models.Ticket.priority), ticket_service.PRIORITIES),
        status_distribution=_distribution(status_rows, ticket_service.STATUSES),
        sentiment_distribution=_distribution(sentiment_rows, ticket_service.SENTIMENTS),
        recent_tickets=[TicketResponse.model_validate(t) for t in recent_tickets],
        recent_activity=[
            RecentActivity(session_id=row["session_id"], last_message_at=row["last_message_at"],
                           preview=row["preview"], last_sentiment=row["last_sentiment"],
                           message_count=row["message_count"])
            for row in memory.conversation_summaries(db, limit=8)
        ],
    )


@router.get("/dashboard/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(database.get_db), _user=Depends(auth.require_agent)):
    """Legacy summary kept so older clients keep working."""
    status_counts = dict(_ticket_counts(db, models.Ticket.status))
    last_hour = models.utcnow() - timedelta(hours=1)
    return DashboardStats(
        total_conversations=_session_count(db),
        active_conversations=_session_count(db, models.Message.created_at >= last_hour),
        escalated_tickets=sum(status_counts.values()),
        open_tickets=status_counts.get("Open", 0),
        resolved_tickets=status_counts.get("Resolved", 0),
        frustrated_customers=_session_count(db, models.Message.sentiment.in_(["frustrated", "angry"])),
    )
