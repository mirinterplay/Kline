"""HTTP routes for K-line sync and query operations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query

from app.application.services import QueryService, SyncService
from app.interface.api.dependencies import get_query_service, get_sync_service
from app.interface.api.schemas import (
    KlineQueryResponseItem,
    SyncKlineRequest,
    SyncResultResponse,
)

router = APIRouter(prefix="/klines", tags=["klines"])


@router.post("/sync", response_model=SyncResultResponse)
def sync_klines(
    payload: SyncKlineRequest,
    service: SyncService = Depends(get_sync_service),
):
    """Sync K-line rows from provider into local storage.

    Args:
        payload: Sync request body.
        service: Application sync service.

    Returns:
        Sync result summary.
    """
    return service.sync_klines(
        symbol=payload.symbol,
        timeframe=payload.timeframe,
        start=payload.start,
        end=payload.end,
    )


@router.get("", response_model=list[KlineQueryResponseItem])
def get_klines(
    symbol: str = Query(...),
    timeframe: str = Query("1d"),
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
    limit: int = Query(500, ge=1, le=5000),
    service: QueryService = Depends(get_query_service),
):
    """Query persisted K-line rows.

    Args:
        symbol: Security code.
        timeframe: K-line timeframe.
        start: Optional query start datetime.
        end: Optional query end datetime.
        limit: Maximum row count.
        service: Application query service.

    Returns:
        K-line response list.
    """
    now = datetime.now(timezone.utc)
    range_end = end or now
    range_start = start or (range_end - timedelta(days=30))

    rows = service.get_klines(
        symbol=symbol,
        timeframe=timeframe,
        start=range_start,
        end=range_end,
        limit=limit,
    )

    return [
        KlineQueryResponseItem(
            symbol=item.symbol,
            market=item.market,
            timeframe=item.timeframe,
            ts=item.ts,
            open=item.open,
            high=item.high,
            low=item.low,
            close=item.close,
            volume=item.volume,
            amount=item.amount,
            source=item.source,
        )
        for item in rows
    ]


if __name__ == "__main__":
    print("router_prefix:", router.prefix)
    print("endpoints:", [r.path for r in router.routes])
