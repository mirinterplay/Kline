"""Pydantic schemas for API request and response payloads."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SyncKlineRequest(BaseModel):
    """Request body for K-line sync API."""

    symbol: str = Field(..., examples=["600519"])
    timeframe: str = Field(default="1d", examples=["1d", "1m", "5m"])
    start: datetime
    end: datetime


class KlineQueryResponseItem(BaseModel):
    """Single K-line response row."""

    symbol: str
    market: str
    timeframe: str
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float | None
    source: str


class SyncResultResponse(BaseModel):
    """Response body for K-line sync API."""

    symbol: str
    timeframe: str
    fetched: int
    upserted: int


if __name__ == "__main__":
    sample = SyncKlineRequest(
        symbol="000001",
        timeframe="1d",
        start="2026-03-01T00:00:00Z",
        end="2026-03-10T00:00:00Z",
    )
    print(sample.model_dump())
