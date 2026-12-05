"""Transient per-operation stage state, separate from the prediction ledger."""
from __future__ import annotations

import json
from pathlib import Path

PATH = Path("data/trap_stages.json")


def load() -> dict:
    try:
        value = json.loads(PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(value, dict):
        raise TypeError(f"Trap stage state must be a JSON object: {PATH}")
    return value


def save(state: dict) -> None:
    if not isinstance(state, dict):
        raise TypeError("Trap stage state must be a dictionary")
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
