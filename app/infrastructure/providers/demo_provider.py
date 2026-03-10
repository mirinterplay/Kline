"""Demo data provider for local development and integration testing."""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from app.domain.entities import KLine
from app.domain.providers import MarketDataProvider


class DemoMarketDataProvider(MarketDataProvider):
    """Generate pseudo K-line data without external dependencies."""

    def fetch_klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> list[KLine]:
        """Generate synthetic K-line rows in requested range.

        Args:
            symbol: Security code.
            timeframe: K-line timeframe.
            start: Start datetime.
            end: End datetime.

        Returns:
            Synthetic KLine list.
        """
        if end <= start:
            return []

        base = 20.0
        point = start.astimezone(timezone.utc)
        interval = self._resolve_step(timeframe)
        data: list[KLine] = []

        while point <= end.astimezone(timezone.utc):
            drift = random.uniform(-0.5, 0.5)
            open_price = max(1.0, base)
            close_price = max(1.0, open_price + drift)
            high_price = max(open_price, close_price) + random.uniform(0.0, 0.3)
            low_price = min(open_price, close_price) - random.uniform(0.0, 0.3)
            volume = random.uniform(1000, 5000)

            data.append(
                KLine(
                    symbol=symbol,
                    market="ab",
                    timeframe=timeframe,
                    ts=point,
                    open=open_price,
                    high=high_price,
                    low=low_price,
                    close=close_price,
                    volume=volume,
                    amount=volume * close_price,
                    source="demo",
                )
            )
            base = close_price
            point += interval

        return data

    @staticmethod
    def _resolve_step(timeframe: str) -> timedelta:
        """Resolve timeframe string to generation interval.

        Args:
            timeframe: Timeframe string.

        Returns:
            Timedelta step size.
        """
        tf = timeframe.lower()
        if tf == "1m":
            return timedelta(minutes=1)
        if tf == "5m":
            return timedelta(minutes=5)
        if tf == "1h":
            return timedelta(hours=1)
        return timedelta(days=1)


if __name__ == "__main__":
    from datetime import timezone

    provider = DemoMarketDataProvider()
    now = datetime.now(timezone.utc)
    rows = provider.fetch_klines(
        symbol="000001",
        timeframe="1d",
        start=now - timedelta(days=3),
        end=now,
    )
    print("rows:", len(rows))
    print(rows[0] if rows else None)
