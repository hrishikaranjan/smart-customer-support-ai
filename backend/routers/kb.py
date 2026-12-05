"""Knowledge-base management (admin only): FAQ CRUD, policy documents, index rebuild."""

import logging
import os
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

import auth
import database
import models
import vector_store
from gemini_client import GeminiError
from schemas import (
    FAQCreate, FAQMutationResponse, FAQResponse, FAQUpdate, IndexStatus,
    KnowledgeBaseOverview, PolicyDocument,
)

logger = logging.getLogger("smartsupport.kb")
router = APIRouter(tags=["knowledge-base"])


def _policy_documents() -> List[PolicyDocument]:
    documents = []
    for path in vector_store.policy_files():
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        documents.append(PolicyDocument(name=os.path.basename(path), characters=len(content), content=content))
    return documents


def _refresh_index(db: Session) -> tuple[dict, bool, str]:
    """Rebuild the search index after a change. The FAQ change itself is already saved,
    so if embedding fails we say so honestly instead of pretending the index is current."""
    try:
        return vector_store.rebuild(db), True, "Saved and the search index was rebuilt."
    except GeminiError as exc:
        reason = exc.user_message
    except Exception:  # noqa: BLE001
        logger.exception("Index rebuild failed")
        reason = "An unexpected error occurred while rebuilding the index."
    return (vector_store.status(db), False,
            f"Saved, but the search index is NOT up to date: {reason} Use 'Rebuild index' to retry.")


def _find_faq(db: Session, faq_id: int) -> models.KBEntry:
    entry = db.query(models.KBEntry).filter(models.KBEntry.id == faq_id).first()
    if entry is None:
        raise HTTPException(status_code=404, detail=f"FAQ entry {faq_id} not found.")
    return entry


def _ensure_unique_title(db: Session, title: str, ignore_id: int | None = None) -> None:
    query = db.query(models.KBEntry).filter(func.lower(models.KBEntry.title) == title.lower())
    if ignore_id is not None:
        query = query.filter(models.KBEntry.id != ignore_id)
    if query.first():
        raise HTTPException(status_code=409, detail="An FAQ entry with this question already exists.")


@router.get("/kb", response_model=KnowledgeBaseOverview)
def knowledge_base_overview(db: Session = Depends(database.get_db), _admin=Depends(auth.require_admin)):
    faqs = db.query(models.KBEntry).order_by(models.KBEntry.id).all()
    return KnowledgeBaseOverview(
        policies=_policy_documents(),
        faqs=[FAQResponse.model_validate(f) for f in faqs],
        index=IndexStatus(**vector_store.status(db)),
    )


@router.get("/kb/status", response_model=IndexStatus)
def index_status(db: Session = Depends(database.get_db), _admin=Depends(auth.require_admin)):
    return IndexStatus(**vector_store.status(db))


@router.post("/kb/faqs", response_model=FAQMutationResponse, status_code=201)
def create_faq(req: FAQCreate, db: Session = Depends(database.get_db),
               admin: auth.TokenUser = Depends(auth.require_admin)):
    _ensure_unique_title(db, req.title)
    entry = models.KBEntry(title=req.title, content=req.content, category=req.category, updated_by=admin.username)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    index, updated, message = _refresh_index(db)
    return FAQMutationResponse(faq=FAQResponse.model_validate(entry), index=IndexStatus(**index),
                               index_updated=updated, message=message)


@router.put("/kb/faqs/{faq_id}", response_model=FAQMutationResponse)
def update_faq(faq_id: int, req: FAQUpdate, db: Session = Depends(database.get_db),
               admin: auth.TokenUser = Depends(auth.require_admin)):
    entry = _find_faq(db, faq_id)
    _ensure_unique_title(db, req.title, ignore_id=faq_id)
    entry.title, entry.content, entry.category = req.title, req.content, req.category
    entry.updated_by, entry.updated_at = admin.username, models.utcnow()
    db.commit()
    db.refresh(entry)
    index, updated, message = _refresh_index(db)
    return FAQMutationResponse(faq=FAQResponse.model_validate(entry), index=IndexStatus(**index),
                               index_updated=updated, message=message)


@router.delete("/kb/faqs/{faq_id}", response_model=FAQMutationResponse)
def delete_faq(faq_id: int, db: Session = Depends(database.get_db), _admin=Depends(auth.require_admin)):
    entry = _find_faq(db, faq_id)
    db.delete(entry)
    db.commit()
    index, updated, message = _refresh_index(db)
    return FAQMutationResponse(faq=None, index=IndexStatus(**index), index_updated=updated, message=message)


@router.post("/kb/rebuild", response_model=IndexStatus)
def rebuild_index(db: Session = Depends(database.get_db), _admin=Depends(auth.require_admin)):
    """Explicit rebuild. Embedding failures are returned as a real error (429/503/...)."""
    return IndexStatus(**vector_store.rebuild(db))
