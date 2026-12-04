from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def select_mode(config: dict[str, Any], queue_size: int) -> str:
    if type(queue_size) is not int or queue_size < 0:
        raise ValueError("queue_size must be a non-negative integer")
    modes = config["abstain"]["triage_modes"]
    threshold = config["abstain"].get("queue_alert_threshold", 200)
    if queue_size >= threshold and "surge" in modes:
        return "surge"
    if queue_size == 0 and "calm" in modes:
        return "calm"
    if "normal" in modes:
        return "normal"
    raise ValueError("No matching triage mode is configured")


def save_state(path: str | Path, state: dict[str, Any]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, destination)


def load_state(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    if not source.is_file():
        return {}
    value = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"Triage state must contain a JSON object: {source}")
    return value
