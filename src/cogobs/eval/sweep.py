from __future__ import annotations

from collections.abc import Sequence

from .metrics import binary_summary


def threshold_sweep(
    rows: Sequence[tuple[float, bool]],
    thresholds: Sequence[tuple[float, float]] | None = None,
) -> list[dict[str, float | int | None]]:
    if any(
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not 0 <= score <= 1
        or type(actual) is not bool
        for score, actual in rows
    ):
        raise ValueError("Rows must contain confidence values in [0, 1] and boolean labels")
    candidates = (
        [
            (floor / 100, ceiling / 100)
            for floor in range(0, 96, 5)
            for ceiling in range(floor + 5, 101, 5)
        ]
        if thresholds is None
        else thresholds
    )
    if not candidates:
        raise ValueError("At least one threshold pair is required")
    results = []
    for floor, ceiling in candidates:
        if not 0 <= floor < ceiling <= 1:
            raise ValueError("Each threshold pair must satisfy 0 <= floor < ceiling <= 1")
        predictions = [
            False if score <= floor else True if score >= ceiling else None
            for score, _ in rows
        ]
        summary = binary_summary([actual for _, actual in rows], predictions)
        results.append(
            {
                "floor": floor,
                "ceiling": ceiling,
                "coverage": summary.coverage,
                "selective_accuracy": summary.selective_accuracy,
                "abstained": summary.abstained,
            }
        )
    return results
