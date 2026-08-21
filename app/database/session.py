"""
PostgreSQL database engine and session management.
"""

import logging
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_engine = None
_SessionLocal = None


def get_engine():
    """Lazily construct and cache the SQLAlchemy engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        db_url = settings.DATABASE_URL
        try:
            _engine = create_engine(
                db_url,
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20,
            )
            logger.info("SQLAlchemy database engine initialized for PostgreSQL")
        except Exception:
            logger.exception("Failed to initialize database engine for URL: %s", db_url)
            raise
    return _engine


def create_tables_if_not_exists():
    """Create all configured database tables if PostgreSQL is accessible."""
    try:
        engine = get_engine()
        from app.models.llm_usage import Base
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully.")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not automatically create PostgreSQL tables: %s", exc)


def get_session_factory():
    """Lazily construct and cache sessionmaker."""
    global _SessionLocal
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _SessionLocal


def get_db_session() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
