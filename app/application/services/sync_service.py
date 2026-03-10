"""Application service for K-line synchronization workflows."""

from __future__ import annotations

from datetime import datetime

from app.domain.entities import KLine
from app.domain.providers import MarketDataProvider
from app.domain.repositories import KLineRepository


class SyncService:
    """Coordinate data fetching, validation, and persistence."""

    def __init__(self, provider: MarketDataProvider, repository: KLineRepository) -> None:
        """Create sync service.

        Args:
            provider: Market data provider implementation.
            repository: K-line repository implementation.
        """
        self.provider = provider
        self.repository = repository

    def sync_klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> dict[str, int | str]:
        """Sync K-line data for one symbol and timeframe.

        Args:
            symbol: Security code.
            timeframe: K-line timeframe.
            start: Sync window start.
            end: Sync window end.

        Returns:
            Dictionary containing symbol, timeframe, fetched count and upserted count.
        """
        raw = self.provider.fetch_klines(
            symbol=symbol,
            timeframe=timeframe,
            start=start,
            end=end,
        )

        normalized: list[KLine] = []
        for item in raw:
            kl = item.normalized()
            kl.validate()
            normalized.append(kl)

        upserted = self.repository.upsert_klines(normalized)
        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe.lower(),
            "fetched": len(normalized),
            "upserted": upserted,
        }


if __name__ == "__main__":
    from datetime import timedelta, timezone

    from app.infrastructure.providers.demo_provider import DemoMarketDataProvider

    class InMemoryKLineRepository(KLineRepository):
        def __init__(self) -> None:
            self.items: list[KLine] = []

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

    repo = InMemoryKLineRepository()
    provider = DemoMarketDataProvider()
    service = SyncService(provider=provider, repository=repo)
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(days=2)
    result = service.sync_klines(symbol="000001", timeframe="1d", start=start_time, end=end_time)
    print(result)
