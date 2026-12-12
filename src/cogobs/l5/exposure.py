"""دادهٔ مواجهه. تا نباشد، E2 ممکن نیست."""
from __future__ import annotations

import json
from pathlib import Path

PATH = Path("data/exposure.json")
MIN_REACH = 1


def load() -> dict:
    try:
        return json.loads(PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def covers(op_id: str, data: dict | None = None) -> bool:
    payload = load() if data is None else data
    record = payload.get(op_id)
    return bool(record) and int(record.get("reach", 0)) >= MIN_REACH


def upgrade(level: str, op_id: str, data: dict | None = None) -> str:
    """E1 → E2 فقط اگر مواجهه پوشش داشته باشد."""
    if level == "E1" and covers(op_id, data):
        return "E2"
    return level
