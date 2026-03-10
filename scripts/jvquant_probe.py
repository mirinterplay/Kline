"""Utility script to inspect raw jvQuant kline response payload."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import jvQuant

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"


def read_env_value(key: str, env_file_path: str | Path | None = None) -> str:
    """Read environment value from OS env first, then `.env` file.

    Args:
        key: Environment variable key.
        env_file_path: Optional custom `.env` path.

    Returns:
        Resolved value string, or empty string when missing.
    """
    if key in os.environ and os.environ[key]:
        return os.environ[key]

    env_path = Path(env_file_path) if env_file_path is not None else DEFAULT_ENV_PATH
    if not env_path.exists():
        return ""

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        current_key, value = line.split("=", 1)
        if current_key.strip() != key:
            continue

        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        return value

    return ""


def main() -> None:
    """Run a sample jvQuant kline query and print response preview."""
    token = read_env_value("JVQUANT_TOKEN")
    if not token:
        raise SystemExit("JVQUANT_TOKEN is required (env or .env)")

    code = read_env_value("JVQUANT_PROBE_CODE") or "000001"
    cate = read_env_value("JVQUANT_CATE") or "stock"
    fq = read_env_value("JVQUANT_FQ") or "不复权"
    ktype = read_env_value("JVQUANT_KLINE_TYPE") or "day"
    limit = int(read_env_value("JVQUANT_KLINE_LIMIT") or "5")

    client = jvQuant.sql_client.Construct(token, logging.INFO)
    rsp = client.kline(code, cate, fq, ktype, limit)

    print("response_type:", type(rsp).__name__)
    if isinstance(rsp, dict):
        print("response_keys:", list(rsp.keys()))
    print(json.dumps(rsp, ensure_ascii=False, indent=2)[:5000])


if __name__ == "__main__":
    main()
