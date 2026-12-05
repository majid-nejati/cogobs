"""لجر پیش‌بینی. هر ادعا باید بعداً تسویه شود."""
from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path


def _read_rows(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as source:
        return [json.loads(line) for line in source]


def add(
    path: str,
    operation_id: str,
    claim: str,
    horizon_days: int,
    threshold: dict,
) -> str:
    prediction_id = uuid.uuid4().hex[:12]
    now = datetime.now(UTC)
    record = {
        "prediction_id": prediction_id,
        "operation_id": operation_id,
        "claim": claim,
        "horizon_days": horizon_days,
        "threshold": threshold,
        "made_at": now.isoformat(timespec="seconds"),
        "due_at": (now + timedelta(days=horizon_days)).isoformat(
            timespec="seconds"
        ),
        "outcome": None,
    }
    with Path(path).open("a", encoding="utf-8") as output:
        output.write(json.dumps(record, ensure_ascii=False) + "\n")
    return prediction_id


def score(path: str, pid: str, outcome: str) -> bool:
    try:
        rows = _read_rows(path)
    except FileNotFoundError:
        return False
    now = datetime.now(UTC).isoformat(timespec="seconds")
    hit = False
    for record in rows:
        if record["prediction_id"] == pid:
            record["outcome"] = outcome
            record["scored_at"] = now
            hit = True
    if hit:
        with Path(path).open("w", encoding="utf-8") as output:
            for record in rows:
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
    return hit


def summary(path: str) -> dict:
    try:
        rows = _read_rows(path)
    except FileNotFoundError:
        return {"n": 0, "scored": 0, "hit_rate": None, "overdue": 0}
    now = datetime.now(UTC)
    scored = [record for record in rows if record["outcome"]]
    hits = sum(1 for record in scored if record["outcome"] == "hit")
    return {
        "n": len(rows),
        "scored": len(scored),
        "hit_rate": round(hits / len(scored), 3) if scored else None,
        "overdue": sum(
            1
            for record in rows
            if not record["outcome"]
            and datetime.fromisoformat(record["due_at"]) < now
        ),
    }
