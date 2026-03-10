"""Repository abstractions for K-line persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities import KLine


class KLineRepository(ABC):
    """Interface for K-line storage and query operations."""

    @abstractmethod
    def upsert_klines(self, klines: list[KLine]) -> int:
        """Insert or update K-line rows.

        Args:
            klines: KLine entities to persist.

        Returns:
            Number of rows processed.
        """
        raise NotImplementedError

    @abstractmethod
    def get_klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
        limit: int = 1000,
    ) -> list[KLine]:
        """Query K-line rows by dimensions and time range.

        Args:
            symbol: Security code.
            timeframe: K-line timeframe.
            start: Inclusive start datetime.
            end: Inclusive end datetime.
            limit: Maximum returned row count.

        Returns:
            KLine entity list.
        """
        raise NotImplementedError


if __name__ == "__main__":
    print("KLineRepository is an abstract interface and should be implemented by infrastructure repositories.")
