"""Abstractions for market data providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities import KLine


class MarketDataProvider(ABC):
    """Interface for upstream market data acquisition."""

    @abstractmethod
    def fetch_klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> list[KLine]:
        """Fetch K-line rows from upstream source.

        Args:
            symbol: Security code.
            timeframe: K-line timeframe.
            start: Start datetime.
            end: End datetime.

        Returns:
            List of KLine entities.
        """
        raise NotImplementedError


if __name__ == "__main__":
    print("MarketDataProvider is an abstract interface and should be implemented by concrete providers.")
