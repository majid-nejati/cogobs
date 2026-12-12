"""نگاشت بردار→فرایند هدف P1..P6. پروکسی؛ باید با کدگذاری انسانی جایگزین شود."""
from __future__ import annotations

import json
from pathlib import Path

PROCESSES = {
    1: "انتخاب توجه",
    2: "کنترل و حافظه",
    3: "وزن‌دهی شواهد",
    4: "رمزگذاری و دوام",
    5: "کالیبراسیون اطمینان",
    6: "حلقهٔ پاداش",
}

FAMILY_DEFAULT = {
    "V1": {1: 1.0},
    "V2": {2: 0.7, 1: 0.3},
    "V3": {4: 0.6, 2: 0.4},
    "V4": {3: 0.7, 5: 0.3},
    "V5": {1: 0.6, 6: 0.4},
    "V6": {3: 0.5, 6: 0.5},
    "V7": {3: 1.0},
    "V8": {3: 0.5, 6: 0.5},
    "V9": {1: 0.5, 3: 0.5},
    "V10": {6: 0.6, 3: 0.4},
    "V11": {4: 0.6, 1: 0.4},
    "V12": {6: 1.0},
    "V13": {1: 0.5, 6: 0.5},
    "V14": {5: 0.6, 3: 0.4},
}
OVERRIDE = {
    "V4.1": {5: 1.0},
    "V4.3": {5: 0.8, 3: 0.2},
    "V12.3": {6: 1.0},
    "V12.5": {6: 0.7, 2: 0.3},
    "V9.4": {3: 0.8, 1: 0.2},
}

REVIEWED = Path("data/process_map_reviewed.json")
_rev: dict[str, dict[int, float]] | None = None


def reload_reviewed() -> None:
    global _rev
    _rev = None


def reviewed() -> dict[str, dict[int, float]]:
    global _rev
    if _rev is None:
        try:
            raw = json.loads(REVIEWED.read_text(encoding="utf-8"))
            _rev = {
                key: {int(process): float(weight) for process, weight in value.items()}
                for key, value in raw.items()
            }
        except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
            _rev = {}
    return _rev


def weights(vid: str) -> dict[int, float]:
    reviewed_map = reviewed()
    if vid in reviewed_map:
        return reviewed_map[vid]
    if vid in OVERRIDE:
        return OVERRIDE[vid]
    return FAMILY_DEFAULT.get(vid.split(".", 1)[0], {3: 1.0})
