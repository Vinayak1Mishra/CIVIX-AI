"""
Prepares the database: creates the tables and, if wanted, the sample data.

This runs next to the web server instead of before it. The server answers at once, which hosting
platforms check, and requests that need the database wait here until it is ready.
"""
import logging
import threading
import time

from sqlalchemy import text

from app import config
from app.database.connection import Base, SessionLocal, engine

logger = logging.getLogger(__name__)
_LOCK_ID = 748_201  # any fixed number: all servers of this app share it

_preparing = threading.Lock()
_ready = False
_last_deadline_check = 0.0
DEADLINE_CHECK_SECONDS = 300


def lock_for_setup(connection):
    """Two servers may start at the same moment: the second one waits for the first."""
    if engine.dialect.name == "postgresql":
        connection.execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": _LOCK_ID})


def ensure_ready():
    global _ready
    if _ready:
        return
    with _preparing:
        if _ready:
            return
        with engine.begin() as connection:
            lock_for_setup(connection)
            Base.metadata.create_all(bind=connection)
        if config.SEED_DEMO_DATA:
            from app.seed import seed_if_empty
            seed_if_empty()
        _ready = True
        logger.info("Database is ready.")


def check_deadlines_if_due():
    """Looks for missed deadlines at most every five minutes."""
    global _last_deadline_check
    if time.monotonic() - _last_deadline_check < DEADLINE_CHECK_SECONDS and _last_deadline_check:
        return
    _last_deadline_check = time.monotonic()
    from app.services.sla_service import check_overdue
    try:
        with SessionLocal() as db:
            check_overdue(db)
    except Exception as e:
        logger.warning("Deadline check failed: %s", e)
