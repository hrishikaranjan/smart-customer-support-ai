"""
main.py - FastAPI application entry point.

Local:   uvicorn main:app --reload
Render:  uvicorn main:app --host 0.0.0.0 --port $PORT
"""

import config  # must be first: loads backend/.env before other modules read env vars

import logging
import os
import threading
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

import database
import gemini_client
import seed
import vector_store
from gemini_client import GeminiError
from routers import auth_router, chat, conversations, dashboard, kb, orders, tickets

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("smartsupport")


def _boot_knowledge_index() -> None:
    """Load/build the FAISS index in the background so the server starts immediately.
    A Gemini outage here must never stop the API from starting (v1 crashed in this case)."""
    db = database.SessionLocal()
    try:
        vector_store.ensure_ready(db)
        logger.info("Knowledge-base index is ready.")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Knowledge-base index not ready yet: %s. Admins can retry with 'Rebuild index'.", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    with database.SessionLocal() as db:
        seed.seed_users(db)
        seed.seed_kb(db)
    if not gemini_client.is_configured():
        logger.error("GEMINI_API_KEY is not set: chat will return an error until it is configured.")
    if os.getenv("DISABLE_INDEX_BOOT") != "1":
        threading.Thread(target=_boot_knowledge_index, daemon=True, name="kb-index-boot").start()
    yield


app = FastAPI(title="SmartSupport AI API", version="2.0.0", lifespan=lifespan)

origins = config.allowed_origins()
if config.IS_PRODUCTION and not origins and not config.ALLOWED_ORIGIN_REGEX:
    logger.error("ALLOWED_ORIGINS is not set: browsers will be blocked by CORS. "
                 "Set it to your Vercel URL, e.g. https://your-app.vercel.app")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=config.ALLOWED_ORIGIN_REGEX,
    allow_credentials=False,  # we use Authorization headers, not cookies
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    logger.info("%s %s -> %s (%.0f ms)", request.method, request.url.path, response.status_code,
                (time.perf_counter() - started) * 1000)
    return response


@app.exception_handler(GeminiError)
async def gemini_error_handler(request: Request, exc: GeminiError):
    headers = {"Retry-After": "5"} if exc.http_status in (429, 503) else None
    return JSONResponse(status_code=exc.http_status, content={"detail": exc.user_message}, headers=headers)


@app.get("/health", tags=["system"])
def health(db: Session = Depends(database.get_db)):
    """Used by Render's health check and by the UI status indicator."""
    try:
        db.execute(text("SELECT 1"))
        database_ok = True
    except Exception:  # noqa: BLE001
        database_ok = False
    index = vector_store.status()
    body = {
        "status": "ok" if database_ok else "error",
        "database": "ok" if database_ok else "unreachable",
        "gemini_configured": gemini_client.is_configured(),
        "knowledge_base": {"ready": index["ready"], "building": index["building"],
                           "chunk_count": index["chunk_count"], "error": index["error"]},
        "environment": config.APP_ENV,
    }
    return JSONResponse(status_code=200 if database_ok else 503, content=body)


for module in (auth_router, chat, conversations, tickets, dashboard, kb, orders):
    app.include_router(module.router)
