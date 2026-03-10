"""Application service for K-line query use cases."""

from __future__ import annotations

from datetime import datetime

from app.domain.repositories import KLineRepository


class QueryService:
    """Encapsulate query-oriented operations for K-line data."""

    def __init__(self, repository: KLineRepository) -> None:
        """Create query service.

        Args:
            repository: K-line repository implementation.
        """
        self.repository = repository

    def get_klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
        limit: int,
    ):
        """Get K-line rows by symbol/timeframe and time range.

        Args:
            symbol: Security code.
            timeframe: K-line timeframe.
            start: Query start datetime.
            end: Query end datetime.
            limit: Max row count.

        Returns:
            List of domain KLine entities from repository.
        """
        return self.repository.get_klines(
            symbol=symbol,
            timeframe=timeframe,
            start=start,
            end=end,
            limit=limit,
        )


if __name__ == "__main__":
    from datetime import timezone

    from app.domain.entities import KLine

    class InMemoryKLineRepository(KLineRepository):
        def __init__(self) -> None:
            self.items = [
                KLine(
                    symbol="000001",
                    market="ab",
                    timeframe="1d",
                    ts=datetime(2026, 3, 9, tzinfo=timezone.utc),
                    open=10.0,
                    high=10.4,
                    low=9.9,
                    close=10.2,
                    volume=1234,
                    amount=12500,
                    source="smoke",
                )
            ]

        def upsert_klines(self, klines: list[KLine]) -> int:
            self.items.extend(klines)
            return len(klines)

        def get_klines(
            self,
            *,
            symbol: str,
            timeframe: str,
            start: datetime,
            end: datetime,
            limit: int = 1000,
        ) -> list[KLine]:
            return self.items[:limit]

    service = QueryService(repository=InMemoryKLineRepository())
    rows = service.get_klines(
        symbol="000001",
        timeframe="1d",
        start=datetime(2026, 3, 1, tzinfo=timezone.utc),
        end=datetime(2026, 3, 31, tzinfo=timezone.utc),
        limit=10,
    )
    print("query_count:", len(rows))
    print(rows[0])
