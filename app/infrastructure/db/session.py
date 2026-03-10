"""Database session and engine setup."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.mysql_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, class_=Session, autoflush=False, autocommit=False)


def get_session() -> Generator[Session, None, None]:
    """Yield a request-scoped database session.

    Yields:
        Active SQLAlchemy session.
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


if __name__ == "__main__":
    print("engine:", engine)
    with SessionLocal() as s:
        print("session_opened:", s is not None)
