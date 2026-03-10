import json
import os
from pathlib import Path
from typing import Any

import requests

SERVER_QUERY_URL = "http://jvQuant.com/query/server"
VALID_MARKETS = {"ab", "hk", "us"}
VALID_TYPES = {"websocket", "sql", "trade"}
# Default to `<project_root>/.env` so execution path does not affect token lookup.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"


def read_env_value(key: str, env_file_path: str | Path | None = None) -> str:
    # Environment variables take precedence over values stored in `.env`.
    if key in os.environ and os.environ[key]:
        return os.environ[key]

    # Read `.env` from project root by default.
    env_path = Path(env_file_path) if env_file_path is not None else DEFAULT_ENV_PATH
    if not env_path.exists():
        return ""

    content = env_path.read_text(encoding="utf-8")
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        current_key, value = line.split("=", 1)
        if current_key.strip() != key:
            continue

        # Strip optional quotes to support `KEY="value"` style entries.
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        return value

    return ""


def query_business_server(
    *,
    market: str,
    type: str,
    token_env_key: str = "JVQUANT_TOKEN",
    timeout: float = 15.0,
) -> Any:
    if not market:
        raise ValueError("market is required")
    if not type:
        raise ValueError("type is required")

    market = market.lower()
    req_type = type.lower()

    if market not in VALID_MARKETS:
        raise ValueError(
            f"Invalid market: {market}. Allowed values: {sorted(VALID_MARKETS)}"
        )
    if req_type not in VALID_TYPES:
        raise ValueError(
            f"Invalid type: {req_type}. Allowed values: {sorted(VALID_TYPES)}"
        )

    token = read_env_value(token_env_key)
    if not token:
        raise ValueError(f"Missing token in .env. Expected key: {token_env_key}")

    try:
        # Server expects market/type/token as query parameters.
        response = requests.get(
            SERVER_QUERY_URL,
            params={"market": market, "type": req_type, "token": token},
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Query failed: {exc}") from exc

    if not response.ok:
        raise RuntimeError(f"Query failed ({response.status_code}): {response.text}")

    # Return native JSON if possible, otherwise return plain text payload.
    content_type = response.headers.get("content-type", "")
    if "application/json" in content_type.lower():
        return response.json()
    return response.text


# Backward-compatible alias with JavaScript naming.
def queryBusinessServer(**kwargs: Any) -> Any:
    return query_business_server(**kwargs)


if __name__ == "__main__":
    demo_market = os.getenv("JVQUANT_MARKET", "ab")
    demo_type = os.getenv("JVQUANT_TYPE", "sql")

    try:
        result = query_business_server(market=demo_market, type=demo_type)
        if isinstance(result, (dict, list)):
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(result)
    except Exception as exc:
        raise SystemExit(f"query_business_server failed: {exc}") from exc
