"""
database.py

SQLAlchemy engine/session setup.

* Local development: SQLite file (support.db) - zero setup.
* Production: set DATABASE_URL to a PostgreSQL URL (Render Postgres, Neon,
  Supabase...). This matters because Render's free web services have an
  ephemeral disk: a SQLite file there is wiped on every deploy/restart.

`init_db()` creates missing tables and adds columns that were introduced in
newer versions of the project, so an old support.db keeps working.
"""

import config  # noqa: F401  (loads .env)
import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        return "sqlite:///./support.db"
    # Render/Heroku style URLs start with postgres://, SQLAlchemy wants postgresql://
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


DATABASE_URL = _database_url()
IS_SQLITE = DATABASE_URL.startswith("sqlite")

# check_same_thread=False: FastAPI may use different threads for one request.
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Columns added after the first release: {table: {column: SQL type}}.
_EXPECTED_COLUMNS = {
    "messages": {"response_ms": "INTEGER", "meta_json": "TEXT"},
    "tickets": {
        "subject": "VARCHAR",
        "customer_name": "VARCHAR",
        "customer_email": "VARCHAR",
        "order_id": "VARCHAR",
        "source": "VARCHAR",
        "updated_at": "TIMESTAMP",
    },
}


def _add_missing_columns() -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    for table, columns in _EXPECTED_COLUMNS.items():
        if table not in existing_tables:
            continue
        present = {col["name"] for col in inspector.get_columns(table)}
        for column, sql_type in columns.items():
            if column not in present:
                with engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))


def init_db() -> None:
    """Create tables if missing, then patch older tables. Called on startup."""
    import models  # noqa: F401  (registers models with Base)
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()


def get_db():
    """FastAPI dependency: one DB session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
