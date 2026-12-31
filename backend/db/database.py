"""SQLAlchemy wiring for the memory store (PostgreSQL via Docker/compose,
or any DATABASE_URL). Persistence is optional: when no DATABASE_URL is set
(or the DB is unreachable) the pipeline keeps working in memory-only mode.
"""
import logging
import os

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.db.models import Base
from backend.db.seed import seed_pantry

log = logging.getLogger("ai_chef.db")

_engine = None
_session_factory = None
_available = False


def init_db() -> bool:
    """Connect to the DB (if configured) and create tables. Idempotent."""
    global _engine, _session_factory, _available
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        log.info("DATABASE_URL not set — running without persistence")
        _engine = None
        _session_factory = None
        _available = False
        return False
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        Base.metadata.create_all(engine)
        _engine = engine
        _session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        _available = True
        _seed()
        log.info("Connected to database: %s", database_url.split("@")[-1])
        return True
    except Exception as exc:  # noqa: BLE001 — never let the DB take the app down
        log.warning("Database unavailable (%s) — running without persistence", exc)
        _engine = None
        _session_factory = None
        _available = False
        return False


def _seed() -> None:
    """Fill the pantry table from pantry.json."""
    db = _session_factory()
    try:
        added = seed_pantry(db)
        log.info("Added %d pantry items to the database", added)
    except Exception as exc:  # noqa: BLE001 — a bad pantry file must not switch off the DB
        db.rollback()
        log.warning("Could not seed the pantry (%s) — continuing", exc)
    finally:
        db.close()


def db_available() -> bool:
    return _available


def session():
    return _session_factory() if _session_factory else None
