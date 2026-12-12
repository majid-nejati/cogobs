"""تاریخ append-only تله. تنها منبع سری زمانی و η."""
from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

PATH = Path("data/traps_history.jsonl")


def new_run() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6]


def append(run_id: str, traps: list[dict]) -> int:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with PATH.open("a", encoding="utf-8") as output:
        for trap in traps:
            record = {
                "run_id": run_id,
                "at": now,
                "operation_id": trap["operation_id"],
                "ti_raw": trap["ti_raw"],
            }
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
    return len(traps)


def _read_rows() -> list[dict]:
    with PATH.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def series(op_id: str) -> list[float]:
    try:
        rows = _read_rows()
    except FileNotFoundError:
        return []
    return [row["ti_raw"] for row in rows if row["operation_id"] == op_id]


def effort(seq: list[float]) -> tuple[list[float], list[float]]:
    """تلاش صعود و نزول: ۱/|Δ|. صعود کند = تلاش ساخت بالا."""
    up, down = [], []
    for earlier, later in pairwise(seq):
        delta = later - earlier
        if delta > 1e-6:
            up.append(round(1 / delta, 6))
        elif delta < -1e-6:
            down.append(round(1 / -delta, 6))
    return up, down
