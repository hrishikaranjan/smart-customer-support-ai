"""Ticket endpoints: customer form + tracking (public), management (staff)."""

import csv
import io
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

import auth
import config
import database
import mock_data
import models
import ticket_service
from ratelimit import check_rate_limit, client_ip
from schemas import (
    NoteCreate, PublicTicketEvent, TicketCreatedResponse, TicketDetail, TicketEventResponse,
    TicketPriority, TicketPublicCreate, TicketResponse, TicketStaffCreate, TicketStatus,
    TicketTrackRequest, TicketTrackResponse, TicketUpdate,
)

router = APIRouter(tags=["tickets"])


def _normalized_order_id(value: Optional[str]) -> Optional[str]:
    return mock_data.normalize_order_id(value) if value else None


def _detail(db: Session, ticket: models.Ticket) -> TicketDetail:
    detail = TicketDetail.model_validate(ticket)
    detail.events = [TicketEventResponse.model_validate(e) for e in ticket_service.list_events(db, ticket.ticket_id)]
    return detail


def _filtered_query(db: Session, status: Optional[str], priority: Optional[str], q: Optional[str]):
    query = db.query(models.Ticket)
    if status:
        query = query.filter(models.Ticket.status == status)
    if priority:
        query = query.filter(models.Ticket.priority == priority)
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(or_(
            models.Ticket.ticket_id.ilike(like), models.Ticket.subject.ilike(like),
            models.Ticket.issue.ilike(like), models.Ticket.customer_name.ilike(like),
            models.Ticket.customer_email.ilike(like), models.Ticket.order_id.ilike(like)))
    return query.order_by(models.Ticket.id.desc())


# ------------------------------------------------------------ public (customers)
# Static paths are declared before "/tickets/{ticket_id}" so they are not swallowed by it.

@router.post("/tickets/public", response_model=TicketCreatedResponse, status_code=201)
def create_public_ticket(req: TicketPublicCreate, request: Request, db: Session = Depends(database.get_db)):
    check_rate_limit(f"ticket:{client_ip(request)}", 10, message="Too many tickets created. Please try again later.")
    ticket = ticket_service.create_ticket(
        db, session_id=req.session_id or f"web-{uuid.uuid4().hex[:12]}", issue=req.issue, subject=req.subject,
        customer_name=req.customer_name, customer_email=req.customer_email.lower(),
        order_id=_normalized_order_id(req.order_id), source="customer_form", actor=f"customer: {req.customer_name}")
    return TicketCreatedResponse(ticket_id=ticket.ticket_id, status=ticket.status,
                                 message="Your ticket was created. Keep the ticket ID to track it.")


@router.post("/tickets/track", response_model=TicketTrackResponse)
def track_ticket(req: TicketTrackRequest, request: Request, db: Session = Depends(database.get_db)):
    check_rate_limit(f"track:{client_ip(request)}", config.PUBLIC_RATE_LIMIT_PER_MIN)
    if not req.email and not req.session_id:
        raise HTTPException(status_code=422, detail="Enter the email you used for the ticket.")
    ticket = ticket_service.get_ticket(db, req.ticket_id)
    owns = ticket is not None and (
        (req.email and ticket.customer_email and ticket.customer_email.lower() == req.email.lower())
        or (req.session_id and ticket.session_id == req.session_id))
    if not owns:  # same answer for "does not exist" and "not yours": do not leak which IDs exist
        raise HTTPException(status_code=404, detail="No ticket found with that ID and email.")
    events = ticket_service.list_events(db, ticket.ticket_id, include_internal=False)
    return TicketTrackResponse(
        ticket_id=ticket.ticket_id, subject=ticket.subject, status=ticket.status, priority=ticket.priority,
        created_at=ticket.created_at, updated_at=ticket.updated_at,
        events=[PublicTicketEvent(event_type=e.event_type, detail=e.detail, created_at=e.created_at) for e in events])


# ------------------------------------------------------------ staff

@router.get("/tickets/export/csv")
def export_tickets_csv(status: Optional[TicketStatus] = None, priority: Optional[TicketPriority] = None,
                       q: Optional[str] = Query(None, max_length=100), db: Session = Depends(database.get_db),
                       _user=Depends(auth.require_agent)):
    def safe(value) -> str:  # stop spreadsheet formula injection
        text = "" if value is None else str(value)
        return "'" + text if text[:1] in ("=", "+", "-", "@") else text

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["ticket_id", "created_at", "status", "priority", "sentiment", "customer_name",
                     "customer_email", "order_id", "subject", "issue", "source"])
    for t in _filtered_query(db, status, priority, q).limit(5000).all():
        writer.writerow([safe(v) for v in (t.ticket_id, t.created_at.isoformat() if t.created_at else "", t.status,
                                           t.priority, t.sentiment, t.customer_name, t.customer_email,
                                           t.order_id, t.subject, t.issue, t.source)])
    return Response(content=buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="tickets.csv"'})


@router.get("/tickets", response_model=List[TicketResponse])
def list_tickets(status: Optional[TicketStatus] = None, priority: Optional[TicketPriority] = None,
                 q: Optional[str] = Query(None, max_length=100), limit: int = Query(200, ge=1, le=500),
                 db: Session = Depends(database.get_db), _user=Depends(auth.require_agent)):
    return _filtered_query(db, status, priority, q).limit(limit).all()


@router.post("/tickets", response_model=TicketDetail, status_code=201)
def create_ticket_as_staff(req: TicketStaffCreate, db: Session = Depends(database.get_db),
                           user: auth.TokenUser = Depends(auth.require_agent)):
    ticket = ticket_service.create_ticket(
        db, session_id=req.session_id or f"staff-{uuid.uuid4().hex[:12]}", issue=req.issue, subject=req.subject,
        priority=req.priority, customer_name=req.customer_name, customer_email=req.customer_email.lower(),
        order_id=_normalized_order_id(req.order_id), source="staff", actor=user.username)
    return _detail(db, ticket)


@router.get("/tickets/{ticket_id}", response_model=TicketDetail)
def get_ticket(ticket_id: str, db: Session = Depends(database.get_db), _user=Depends(auth.require_agent)):
    ticket = ticket_service.get_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
    return _detail(db, ticket)


@router.patch("/tickets/{ticket_id}", response_model=TicketDetail)
def update_ticket(ticket_id: str, req: TicketUpdate, db: Session = Depends(database.get_db),
                  user: auth.TokenUser = Depends(auth.require_agent)):
    ticket = ticket_service.get_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
    changes = {key: value for key, value in req.model_dump().items() if value is not None}
    if not changes:
        raise HTTPException(status_code=400, detail="Nothing to update.")
    ticket_service.update_ticket(db, ticket, user.username, **changes)
    return _detail(db, ticket)


@router.post("/tickets/{ticket_id}/notes", response_model=TicketEventResponse, status_code=201)
def add_ticket_note(ticket_id: str, req: NoteCreate, db: Session = Depends(database.get_db),
                    user: auth.TokenUser = Depends(auth.require_agent)):
    ticket = ticket_service.get_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
    return ticket_service.add_note(db, ticket, user.username, req.text, internal=req.internal)
