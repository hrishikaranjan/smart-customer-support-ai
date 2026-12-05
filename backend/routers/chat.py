"""Customer chat endpoints (public - customers are anonymous, identified by session id)."""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from sqlalchemy.orm import Session

import agent
import config
import database
import memory
from gemini_client import GeminiError
from ratelimit import check_rate_limit, client_ip
from schemas import ChatRequest, ChatResponse, HistoryMessage, SESSION_ID_PATTERN

logger = logging.getLogger("smartsupport.chat")
router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, request: Request, db: Session = Depends(database.get_db)):
    check_rate_limit(f"chat:{client_ip(request)}", config.CHAT_RATE_LIMIT_PER_MIN,
                     message="You are sending messages too quickly. Please wait a moment.")
    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    try:
        result = agent.handle_chat_message(db, req.session_id, message)
    except GeminiError:
        raise  # handled in main.py with the right status code and a safe message
    except Exception:
        logger.exception("Unexpected error while handling /chat")
        raise HTTPException(status_code=500, detail="Something went wrong while processing your message. Please try again.")
    return ChatResponse(**result)


@router.get("/chat/history/{session_id}", response_model=List[HistoryMessage])
def chat_history(session_id: str = Path(..., pattern=SESSION_ID_PATTERN), db: Session = Depends(database.get_db)):
    """Restores a customer's own chat after a page refresh (the session id is the secret)."""
    history = []
    for row in memory.get_session_messages(db, session_id):
        meta = memory.message_meta(row)
        history.append(HistoryMessage(id=row.id, role=row.role, content=row.content, created_at=row.created_at,
                                      cards=meta.get("cards", []), sources=meta.get("sources", [])))
    return history
