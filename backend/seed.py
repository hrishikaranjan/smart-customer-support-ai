"""
seed.py

Start-up seeding (idempotent - safe to run on every boot):
  * staff accounts (admin + agent) from environment variables
  * FAQ entries from knowledge_base/faq.txt, once, so the admin UI has data
"""

import os
import re
import logging

from sqlalchemy.orm import Session

import auth
import config
import models
import vector_store

logger = logging.getLogger("smartsupport.seed")

# (username env, password env, role, dev default username, dev default password)
_ACCOUNTS = [
    ("ADMIN_USERNAME", "ADMIN_PASSWORD", "admin", "admin", "admin123"),
    ("AGENT_USERNAME", "AGENT_PASSWORD", "agent", "agent", "agent123"),
]


def seed_users(db: Session) -> None:
    """Create staff accounts; keep their password in sync with the environment.

    Development: falls back to demo passwords (admin123 / agent123).
    Production: NO default passwords - an account is only created when its
    password variable is set, so the deployed app never ships with known credentials.
    """
    for username_env, password_env, role, default_user, default_pass in _ACCOUNTS:
        username = os.getenv(username_env, default_user).strip() or default_user
        password = os.getenv(password_env, "").strip()
        if not password:
            if config.IS_PRODUCTION:
                logger.error("%s is not set: the '%s' account was NOT created.", password_env, role)
                continue
            password = default_pass
            logger.warning("Using the demo password for '%s'. Set %s in backend/.env.", username, password_env)

        user = db.query(models.User).filter(models.User.username == username).first()
        if user is None:
            password_hash, salt = auth.hash_password(password)
            db.add(models.User(username=username, password_hash=password_hash, salt=salt, role=role))
            logger.info("Created %s account '%s'", role, username)
        else:
            user.role = role
            if not auth.verify_password(password, user.password_hash, user.salt):
                user.password_hash, user.salt = auth.hash_password(password)
                logger.info("Updated password of '%s' from the environment", username)
    db.commit()


def parse_faq_file(text: str) -> list[tuple[str, str]]:
    """Parse 'Q: ... / A: ...' blocks of faq.txt into (question, answer) pairs."""
    pairs: list[tuple[str, str]] = []
    question, answer, current = None, [], None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("Q:"):
            if question and answer:
                pairs.append((question, " ".join(answer)))
            question, answer, current = line[2:].strip(), [], "q"
        elif line.startswith("A:"):
            answer, current = [line[2:].strip()], "a"
        elif line and current == "a":
            answer.append(line)
        elif line and current == "q":
            question += " " + line
    if question and answer:
        pairs.append((question, " ".join(answer)))
    return [(re.sub(r"\s+", " ", q), re.sub(r"\s+", " ", a)) for q, a in pairs]


def seed_kb(db: Session) -> None:
    """Import faq.txt into the FAQ table exactly once (admin deletions are respected)."""
    if db.query(models.AppSetting).filter(models.AppSetting.key == "faq_seeded").first():
        return
    path = os.path.join(vector_store.KB_DIR, vector_store.FAQ_SEED_FILE)
    if os.path.exists(path) and db.query(models.KBEntry).count() == 0:
        with open(path, "r", encoding="utf-8") as f:
            for question, answer in parse_faq_file(f.read()):
                db.add(models.KBEntry(title=question, content=answer, category="FAQ", updated_by="seed"))
    db.add(models.AppSetting(key="faq_seeded", value="1"))
    db.commit()
