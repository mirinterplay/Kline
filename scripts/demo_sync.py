from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.application.services import SyncService
from app.infrastructure.db.session import SessionLocal
from app.infrastructure.providers.demo_provider import DemoMarketDataProvider
from app.infrastructure.repositories_mysql import MySQLKLineRepository


def main() -> None:
    with SessionLocal() as session:  # type: Session
        service = SyncService(
            provider=DemoMarketDataProvider(),
            repository=MySQLKLineRepository(session),
        )
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=30)
        result = service.sync_klines(
            symbol="600519",
            timeframe="1d",
            start=start,
            end=end,
        )
        print(result)


if __name__ == "__main__":
    main()
