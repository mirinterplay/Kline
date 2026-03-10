"""FastAPI dependency providers."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.services import QueryService, SyncService
from app.core.config import settings
from app.infrastructure.db.session import get_session
from app.infrastructure.providers.demo_provider import DemoMarketDataProvider
from app.infrastructure.providers.jvquant_provider import JvQuantProvider
from app.infrastructure.repositories_mysql import MySQLKLineRepository


def _build_provider():
    """Build market data provider based on runtime settings.

    Returns:
        Provider instance selected by `DATA_PROVIDER`.
    """
    provider_name = settings.data_provider.strip().lower()
    if provider_name == "jvquant":
        return JvQuantProvider(
            token=settings.jvquant_token,
            cate=settings.jvquant_cate,
            fq=settings.jvquant_fq,
            log_level=settings.jvquant_log_level,
        )
    return DemoMarketDataProvider()


def get_sync_service(session: Session = Depends(get_session)) -> SyncService:
    """Create SyncService dependency for API handlers.

    Args:
        session: Current SQLAlchemy session.

    Returns:
        Configured SyncService instance.
    """
    repository = MySQLKLineRepository(session)
    provider = _build_provider()
    return SyncService(provider=provider, repository=repository)


def get_query_service(session: Session = Depends(get_session)) -> QueryService:
    """Create QueryService dependency for API handlers.

    Args:
        session: Current SQLAlchemy session.

    Returns:
        Configured QueryService instance.
    """
    repository = MySQLKLineRepository(session)
    return QueryService(repository=repository)


if __name__ == "__main__":
    provider = _build_provider()
    print("provider_type:", type(provider).__name__)
