from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from pathlib import Path

import yaml

from .cost import decision_cost


def select_thresholds(
    rows: Sequence[tuple[float, bool]],
    costs: Mapping[str, float],
    candidates: Sequence[tuple[float, float]] | None = None,
) -> dict[str, float]:
    if not rows:
        raise ValueError("At least one labeled row is required")
    if any(
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not 0 <= score <= 1
        or type(actual) is not bool
        for score, actual in rows
    ):
        raise ValueError("Rows must contain confidence values in [0, 1] and boolean labels")
    choices = candidates if candidates is not None else [
        (floor / 100, ceiling / 100)
        for floor in range(0, 96, 5)
        for ceiling in range(floor + 5, 101, 5)
    ]
    if not choices:
        raise ValueError("At least one threshold pair is required")
    best: tuple[float, int, float, float] | None = None
    for floor, ceiling in choices:
        if not 0 <= floor < ceiling <= 1:
            raise ValueError("Each threshold pair must satisfy 0 <= floor < ceiling <= 1")
        total_cost, decided = 0.0, 0
        for confidence, actual in rows:
            prediction = False if confidence <= floor else True if confidence >= ceiling else None
            decided += prediction is not None
            total_cost += decision_cost(prediction, actual, costs)
        candidate = (total_cost, -decided, floor, ceiling)
        if best is None or candidate < best:
            best = candidate
    assert best is not None
    return {"floor": round(best[2], 3), "ceiling": round(best[3], 3)}


def write_thresholds(path: str | Path, per_language: Mapping[str, Mapping[str, float]]) -> None:
    if any(lang not in {"fa", "ar", "en"} for lang in per_language):
        raise ValueError("Thresholds may only be specified for fa, ar, and en")
    normalized: dict[str, dict[str, float]] = {}
    for lang, thresholds in sorted(per_language.items()):
        floor, ceiling = thresholds.get("floor"), thresholds.get("ceiling")
        if (
            not isinstance(floor, (int, float))
            or isinstance(floor, bool)
            or not isinstance(ceiling, (int, float))
            or isinstance(ceiling, bool)
            or not 0 <= floor < ceiling <= 1
        ):
            raise ValueError(f"Invalid floor/ceiling thresholds for {lang}")
        normalized[lang] = {"floor": float(floor), "ceiling": float(ceiling)}
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(
        yaml.safe_dump({"abstain": {"per_lang": normalized}}, sort_keys=True),
        encoding="utf-8",
    )
    os.replace(temporary, destination)
