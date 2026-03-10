"""Time utility helpers."""

from __future__ import annotations

from datetime import datetime, timezone


def ensure_utc(dt: datetime) -> datetime:
    """Convert datetime to timezone-aware UTC.

    Args:
        dt: Input datetime, naive or timezone-aware.

    Returns:
        Datetime converted to UTC.
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


if __name__ == "__main__":
    from datetime import datetime

    naive = datetime(2026, 3, 10, 12, 0, 0)
    aware = ensure_utc(naive)
    print("input:", naive, "tzinfo:", naive.tzinfo)
    print("output:", aware, "tzinfo:", aware.tzinfo)
