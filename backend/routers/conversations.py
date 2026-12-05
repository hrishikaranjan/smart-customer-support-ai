"""Conversation history: staff see everything, customers only their own sessions."""

import re
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

import auth
import config
import database
import memory
from ratelimit import check_rate_limit, client_ip
from schemas import ConversationSummary, MessageResponse

router = APIRouter(tags=["conversations"])
_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


# NOTE: "/conversations/mine" must be declared before "/conversations/{session_id}".
@router.get("/conversations/mine", response_model=List[ConversationSummary])
def my_conversations(request: Request, ids: str = Query("", max_length=2000),
                     db: Session = Depends(database.get_db)):
    """Customer view: summaries for the session ids stored in the customer's own browser."""
    check_rate_limit(f"history:{client_ip(request)}", config.PUBLIC_RATE_LIMIT_PER_MIN)
    session_ids = [item for item in ids.split(",") if _SESSION_RE.match(item.strip())][:20]
    if not session_ids:
        return []
    summaries = memory.conversation_summaries(db, session_ids=session_ids)
    for summary in summaries:
        summary["last_sentiment"] = None  # sentiment is internal staff information
    return summaries


@router.get("/conversations", response_model=List[ConversationSummary])
def list_conversations(db: Session = Depends(database.get_db), _user=Depends(auth.require_agent)):
    return memory.conversation_summaries(db, limit=200)


@router.get("/conversations/{session_id}", response_model=List[MessageResponse])
def get_conversation(session_id: str, db: Session = Depends(database.get_db), _user=Depends(auth.require_agent)):
    history = memory.get_session_messages(db, session_id)
    if not history:
        raise HTTPException(status_code=404, detail=f"No conversation found for session '{session_id}'.")
    return history
