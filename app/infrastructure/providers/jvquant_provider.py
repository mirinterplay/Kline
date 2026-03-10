"""jvQuant market data provider implementation.

This provider adapts `jvQuant.sql_client.Construct.kline` response payloads into
project `KLine` entities.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any

from app.domain.entities import KLine
from app.domain.providers import MarketDataProvider

try:
    import jvQuant
except Exception:  # pragma: no cover
    jvQuant = None


_JVQUANT_TIMEFRAME_MAP = {
    "1d": "day",
    "day": "day",
    "1w": "week",
    "week": "week",
    "1mo": "month",
    "month": "month",
}

_JVQUANT_FIELD_ALIAS = {
    "date": "date",
    "day": "date",
    "datetime": "date",
    "time": "date",
    "日期": "date",
    "时间": "date",
    "open": "open",
    "o": "open",
    "开盘": "open",
    "close": "close",
    "c": "close",
    "收盘": "close",
    "high": "high",
    "h": "high",
    "最高": "high",
    "low": "low",
    "l": "low",
    "最低": "low",
    "volume": "volume",
    "vol": "volume",
    "v": "volume",
    "成交量": "volume",
    "amount": "amount",
    "amt": "amount",
    "turnover": "amount",
    "成交额": "amount",
}


class JvQuantProvider(MarketDataProvider):
    """Fetch K-line data from jvQuant SQL client.

    This adapter calls `sqlclient.kline(code, cate, fq, type, limit)` and converts
    returned rows into domain `KLine` objects.
    """

    def __init__(
        self,
        *,
        token: str,
        cate: str = "stock",
        fq: str = "不复权",
        log_level: int = logging.INFO,
    ) -> None:
        """Initialize jvQuant client.

        Args:
            token: jvQuant authorization token.
            cate: Security category, such as `stock`, `bond`, `etf`, `index`.
            fq: Adjust type, such as `前复权`, `后复权`, `不复权`.
            log_level: Logging level for underlying jvQuant client.

        Raises:
            RuntimeError: If `jvQuant` package is not available.
            ValueError: If token is empty.
        """
        if jvQuant is None:
            raise RuntimeError("jvQuant package is not installed in current environment")
        if not token:
            raise ValueError("JVQUANT_TOKEN is required when DATA_PROVIDER=jvquant")

        self._token = token
        self._cate = cate
        self._fq = fq
        self._log_level = log_level
        self._client = jvQuant.sql_client.Construct(token, log_level)

    def fetch_klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> list[KLine]:
        """Fetch and parse K-line data in a time range.

        Args:
            symbol: Security code (e.g. `000001`).
            timeframe: Internal timeframe (`1d`, `day`, `1w`, `week`, `1mo`, `month`).
            start: Range start time.
            end: Range end time.

        Returns:
            Parsed and filtered KLine list sorted by timestamp ascending.

        Raises:
            ValueError: If timeframe is not supported.
            RuntimeError: If jvQuant response code is not success.
        """
        if end <= start:
            return []

        jv_type = _JVQUANT_TIMEFRAME_MAP.get(timeframe.lower())
        if not jv_type:
            raise ValueError(
                f"Unsupported timeframe for jvQuant: {timeframe}. "
                f"Allowed: {sorted(set(_JVQUANT_TIMEFRAME_MAP.keys()))}"
            )

        # jvQuant kline endpoint is count-based (`limit`), then filtered locally.
        limit = self._estimate_limit(start=start, end=end, jv_type=jv_type)
        rsp = self._client.kline(symbol, self._cate, self._fq, jv_type, limit)
        return self._parse_response(
            symbol=symbol,
            timeframe=timeframe,
            payload=rsp,
            start=start,
            end=end,
        )

    @staticmethod
    def _estimate_limit(*, start: datetime, end: datetime, jv_type: str) -> int:
        """Estimate jvQuant limit based on requested time span.

        Args:
            start: Range start datetime.
            end: Range end datetime.
            jv_type: jvQuant timeframe (`day`, `week`, `month`).

        Returns:
            An upper bounded integer limit for jvQuant query.
        """
        span_days = max(1, (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).days + 5)
        if jv_type == "day":
            return min(max(span_days, 30), 8000)
        if jv_type == "week":
            weeks = max(1, span_days // 7 + 5)
            return min(max(weeks, 20), 2000)
        months = max(1, span_days // 30 + 5)
        return min(max(months, 24), 1200)

    def _parse_response(
        self,
        *,
        symbol: str,
        timeframe: str,
        payload: Any,
        start: datetime,
        end: datetime,
    ) -> list[KLine]:
        """Convert jvQuant response payload into domain entities.

        Args:
            symbol: Security code.
            timeframe: Internal timeframe.
            payload: Raw response from jvQuant client.
            start: Range start for local filter.
            end: Range end for local filter.

        Returns:
            KLine entity list.
        """
        rows = self._extract_rows(payload)
        out: list[KLine] = []

        start_utc = start.astimezone(timezone.utc)
        end_utc = end.astimezone(timezone.utc)

        for row in rows:
            ts = self._parse_ts(row)
            if ts is None:
                continue
            ts_utc = ts.astimezone(timezone.utc)
            if ts_utc < start_utc or ts_utc > end_utc:
                continue

            o = self._pick_float(row, ["open"])
            h = self._pick_float(row, ["high"])
            l = self._pick_float(row, ["low"])
            c = self._pick_float(row, ["close"])
            v = self._pick_float(row, ["volume"])
            a = self._pick_optional_float(row, ["amount"])

            if any(x is None for x in [o, h, l, c, v]):
                continue

            out.append(
                KLine(
                    symbol=symbol,
                    market="ab",
                    timeframe=timeframe,
                    ts=ts_utc,
                    open=o,
                    high=h,
                    low=l,
                    close=c,
                    volume=v,
                    amount=a,
                    source="jvquant",
                )
            )

        out.sort(key=lambda x: x.ts)
        return out

    def _extract_rows(self, payload: Any) -> list[dict[str, Any]]:
        """Extract normalized row dictionaries from jvQuant payload.

        Supports two common response shapes:

        1. Direct list of row objects.
        2. Official kline shape:
           `{"code": 0, "data": {"fields": [...], "list": [[...], ...]}}`

        Args:
            payload: Raw response payload.

        Returns:
            List of normalized row dictionaries using canonical keys:
            `date`, `open`, `close`, `high`, `low`, `volume`, `amount`.

        Raises:
            RuntimeError: If response code indicates failure.
        """
        if isinstance(payload, list):
            return [self._normalize_row_dict(x) for x in payload if isinstance(x, dict)]

        if not isinstance(payload, dict):
            return []

        # Official jvQuant response status convention.
        if "code" in payload and payload.get("code") not in (0, "0"):
            raise RuntimeError(
                f"jvQuant kline failed: code={payload.get('code')}, "
                f"message={payload.get('message', '')}"
            )

        data_obj = payload.get("data")
        if isinstance(data_obj, dict):
            rows = self._extract_rows_from_data(data_obj)
            if rows:
                return rows

        # Backward-compatible fallbacks.
        for key in ["datas", "data", "list", "items", "klines", "kline"]:
            value = payload.get(key)
            if isinstance(value, list):
                if value and isinstance(value[0], dict):
                    return [self._normalize_row_dict(x) for x in value if isinstance(x, dict)]
                if value and isinstance(value[0], (list, tuple)):
                    return [self._normalize_row_by_position(x) for x in value if isinstance(x, (list, tuple))]

        result = payload.get("result")
        if isinstance(result, dict):
            for key in ["datas", "data", "list", "items", "klines", "kline"]:
                value = result.get(key)
                if isinstance(value, list) and value and isinstance(value[0], dict):
                    return [self._normalize_row_dict(x) for x in value if isinstance(x, dict)]

        return []

    def _extract_rows_from_data(self, data_obj: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract rows from `payload['data']` object.

        Args:
            data_obj: The nested data payload.

        Returns:
            Normalized row dictionaries.
        """
        raw_rows = data_obj.get("list")
        if not isinstance(raw_rows, list) or not raw_rows:
            return []

        # Shape A: list[dict]
        if isinstance(raw_rows[0], dict):
            return [self._normalize_row_dict(x) for x in raw_rows if isinstance(x, dict)]

        # Shape B: list[list] + fields
        fields = data_obj.get("fields")
        if isinstance(fields, list) and fields and isinstance(raw_rows[0], (list, tuple)):
            return self._normalize_rows_by_fields(raw_rows, fields)

        # Shape C: list[list] without fields (fallback by position)
        if isinstance(raw_rows[0], (list, tuple)):
            return [self._normalize_row_by_position(x) for x in raw_rows if isinstance(x, (list, tuple))]

        return []

    def _normalize_rows_by_fields(
        self,
        raw_rows: list[Any],
        fields: list[Any],
    ) -> list[dict[str, Any]]:
        """Normalize `list[list]` rows based on jvQuant fields metadata.

        Args:
            raw_rows: Raw rows, typically each row is a value array.
            fields: Field name array from jvQuant payload.

        Returns:
            Canonical dictionary rows.
        """
        canonical_fields: list[str | None] = []
        for item in fields:
            raw_field = str(item).strip() if item is not None else ""
            canonical_fields.append(_JVQUANT_FIELD_ALIAS.get(raw_field))

        normalized: list[dict[str, Any]] = []
        for row in raw_rows:
            if not isinstance(row, (list, tuple)):
                continue

            item: dict[str, Any] = {}
            for idx, value in enumerate(row):
                if idx >= len(canonical_fields):
                    break
                key = canonical_fields[idx]
                if key:
                    item[key] = value

            if item:
                normalized.append(item)

        return normalized

    @staticmethod
    def _normalize_row_dict(row: dict[str, Any]) -> dict[str, Any]:
        """Normalize a dictionary row key names to canonical English keys.

        Args:
            row: Raw dictionary row.

        Returns:
            Canonical dictionary row.
        """
        out: dict[str, Any] = {}
        for raw_key, value in row.items():
            key = _JVQUANT_FIELD_ALIAS.get(str(raw_key).strip())
            if key:
                out[key] = value
        return out

    @staticmethod
    def _normalize_row_by_position(row: list[Any] | tuple[Any, ...]) -> dict[str, Any]:
        """Fallback normalizer for list rows without explicit fields metadata.

        Args:
            row: Raw row values in assumed order:
                date, open, close, high, low, volume, amount, ...

        Returns:
            Canonical dictionary row.
        """
        mapping = ["date", "open", "close", "high", "low", "volume", "amount"]
        out: dict[str, Any] = {}
        for idx, key in enumerate(mapping):
            if idx >= len(row):
                break
            out[key] = row[idx]
        return out

    @staticmethod
    def _parse_ts(row: dict[str, Any]) -> datetime | None:
        """Parse timestamp from a normalized or raw row.

        Args:
            row: Row dictionary.

        Returns:
            Parsed datetime in timezone-aware form or `None`.
        """
        for key in ["date", "time", "day", "ts", "datetime", "日期", "时间"]:
            raw = row.get(key)
            if raw is None:
                continue
            parsed = JvQuantProvider._try_parse_datetime(raw)
            if parsed is not None:
                return parsed
        return None

    @staticmethod
    def _try_parse_datetime(raw: Any) -> datetime | None:
        """Parse common datetime formats from jvQuant fields.

        Args:
            raw: Raw datetime value.

        Returns:
            Timezone-aware datetime (UTC) or `None`.
        """
        if isinstance(raw, datetime):
            if raw.tzinfo is None:
                return raw.replace(tzinfo=timezone.utc)
            return raw

        if isinstance(raw, (int, float)):
            if raw > 1_000_000_000_000:
                return datetime.fromtimestamp(raw / 1000, tz=timezone.utc)
            return datetime.fromtimestamp(raw, tz=timezone.utc)

        if not isinstance(raw, str):
            return None

        s = raw.strip()
        if not s:
            return None

        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y%m%d",
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
            "%Y%m%d%H%M%S",
        ]
        for fmt in formats:
            try:
                dt = datetime.strptime(s, fmt)
                return dt.replace(tzinfo=timezone.utc)
            except ValueError:
                continue

        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            return None

    @staticmethod
    def _pick_float(row: dict[str, Any], keys: list[str]) -> float | None:
        """Pick first parsable float value by key priority.

        Args:
            row: Source dictionary.
            keys: Candidate keys in descending priority.

        Returns:
            Float value if any key is parsable, otherwise `None`.
        """
        for key in keys:
            if key not in row:
                continue
            try:
                return float(row[key])
            except (TypeError, ValueError):
                continue
        return None

    @staticmethod
    def _pick_optional_float(row: dict[str, Any], keys: list[str]) -> float | None:
        """Pick optional float value.

        Args:
            row: Source dictionary.
            keys: Candidate keys.

        Returns:
            Float value if parsable, otherwise `None`.
        """
        return JvQuantProvider._pick_float(row, keys)


if __name__ == "__main__":
    from datetime import timezone

    sample_payload = {
        "code": 0,
        "cnt": 7,
        "message": "",
        "data": {
            "code": "000001",
            "name": "平安银行",
            "type": "day",
            "count": 2,
            "fq": "不复权",
            "fields": ["日期", "开盘", "收盘", "最高", "最低", "成交量", "成交额"],
            "list": [
                ["2026-03-10", "10.77", "10.81", "10.81", "10.73", "790112", "850573536"],
                ["2026-03-09", "10.79", "10.76", "10.82", "10.74", "835892", "900716851"],
            ],
        },
    }

    parser = JvQuantProvider.__new__(JvQuantProvider)
    rows = parser._parse_response(
        symbol="000001",
        timeframe="1d",
        payload=sample_payload,
        start=datetime(2026, 3, 1, tzinfo=timezone.utc),
        end=datetime(2026, 3, 31, tzinfo=timezone.utc),
    )
    print("parsed_rows:", len(rows))
    print(rows[0] if rows else None)
