"""Domain entity definitions for K-line data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.core.timeutils import ensure_utc


@dataclass(frozen=True)
class KLine:
    """Single OHLCV K-line data point.

    Attributes:
        symbol: Security code.
        market: Market code, e.g. `ab`, `hk`, `us`.
        timeframe: K-line timeframe, e.g. `1d`, `1w`.
        ts: K-line timestamp.
        open: Open price.
        high: High price.
        low: Low price.
        close: Close price.
        volume: Volume value.
        amount: Turnover amount.
        source: Data source tag.
    """

    symbol: str
    market: str
    timeframe: str
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float | None = None
    source: str = "unknown"

    def validate(self) -> None:
        """Validate business constraints for a K-line point.

        Raises:
            ValueError: If any required field is invalid or prices are inconsistent.
        """
        if not self.symbol:
            raise ValueError("symbol is required")
        if not self.timeframe:
            raise ValueError("timeframe is required")
        if self.high < self.low:
            raise ValueError("high must be >= low")
        if not (self.low <= self.open <= self.high):
            raise ValueError("open must be between low/high")
        if not (self.low <= self.close <= self.high):
            raise ValueError("close must be between low/high")
        if self.volume < 0:
            raise ValueError("volume must be >= 0")

    def normalized(self) -> "KLine":
        """Return normalized K-line entity for storage consistency.

        Normalization rules:

        1. Symbol is upper-cased.
        2. Market and timeframe are lower-cased.
        3. Timestamp is converted to UTC.
        4. Numeric fields are cast to float.

        Returns:
            Normalized immutable KLine object.
        """
        return KLine(
            symbol=self.symbol.upper(),
            market=self.market.lower(),
            timeframe=self.timeframe.lower(),
            ts=ensure_utc(self.ts),
            open=float(self.open),
            high=float(self.high),
            low=float(self.low),
            close=float(self.close),
            volume=float(self.volume),
            amount=None if self.amount is None else float(self.amount),
            source=self.source,
        )


if __name__ == "__main__":
    sample = KLine(
        symbol="000001",
        market="AB",
        timeframe="1D",
        ts=datetime(2026, 3, 10, 0, 0, 0),
        open=10.0,
        high=10.5,
        low=9.8,
        close=10.2,
        volume=100000,
        amount=1020000,
        source="smoke",
    )
    normalized = sample.normalized()
    normalized.validate()
    print(normalized)
