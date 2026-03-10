"""MySQL repository implementation for K-line storage and querying."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.orm import Session

from app.domain.entities import KLine
from app.domain.repositories import KLineRepository
from app.infrastructure.db.models import KLineModel


class MySQLKLineRepository(KLineRepository):
    """Persist and query K-line data via MySQL."""

    def __init__(self, session: Session) -> None:
        """Create repository instance.

        Args:
            session: SQLAlchemy session bound to MySQL.
        """
        self.session = session

    def upsert_klines(self, klines: list[KLine]) -> int:
        """Insert or update K-line rows in batch.

        Args:
            klines: KLine entities to persist.

        Returns:
            Number of input rows attempted for upsert.
        """
        if not klines:
            return 0

        values = [
            {
                "symbol": k.symbol,
                "market": k.market,
                "timeframe": k.timeframe,
                "ts": k.ts,
                "open": k.open,
                "high": k.high,
                "low": k.low,
                "close": k.close,
                "volume": k.volume,
                "amount": k.amount,
                "source": k.source,
            }
            for k in klines
        ]

        stmt = insert(KLineModel).values(values)
        upsert_stmt = stmt.on_duplicate_key_update(
            open=stmt.inserted.open,
            high=stmt.inserted.high,
            low=stmt.inserted.low,
            close=stmt.inserted.close,
            volume=stmt.inserted.volume,
            amount=stmt.inserted.amount,
            source=stmt.inserted.source,
        )
        self.session.execute(upsert_stmt)
        self.session.commit()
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
        """Query K-line rows by dimensions and time range.

        Args:
            symbol: Security code.
            timeframe: K-line timeframe.
            start: Inclusive start datetime.
            end: Inclusive end datetime.
            limit: Maximum returned row count.

        Returns:
            KLine entity list sorted by timestamp ascending.
        """
        stmt = (
            select(KLineModel)
            .where(KLineModel.symbol == symbol.upper())
            .where(KLineModel.timeframe == timeframe.lower())
            .where(KLineModel.ts >= start)
            .where(KLineModel.ts <= end)
            .order_by(KLineModel.ts.asc())
            .limit(limit)
        )

        rows = self.session.execute(stmt).scalars().all()
        return [
            KLine(
                symbol=row.symbol,
                market=row.market,
                timeframe=row.timeframe,
                ts=row.ts,
                open=row.open,
                high=row.high,
                low=row.low,
                close=row.close,
                volume=row.volume,
                amount=row.amount,
                source=row.source,
            )
            for row in rows
        ]


if __name__ == "__main__":
    from app.infrastructure.db.session import SessionLocal

    with SessionLocal() as session:
        repo = MySQLKLineRepository(session)
        print("repository_ready:", isinstance(repo, MySQLKLineRepository))
