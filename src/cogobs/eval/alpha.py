from __future__ import annotations

import random
from collections.abc import Hashable, Sequence

from .metrics import nominal_alpha


def bootstrap_alpha(
    codings: Sequence[Sequence[Hashable | None]],
    *,
    iterations: int = 500,
    seed: int = 13,
) -> dict[str, float | int | None]:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    point = nominal_alpha(codings)
    if point is None or not codings:
        return {"alpha": point, "ci_low": None, "ci_high": None, "valid": 0}
    generator = random.Random(seed)
    samples: list[float] = []
    for _ in range(iterations):
        sample = [codings[generator.randrange(len(codings))] for _ in codings]
        value = nominal_alpha(sample)
        if value is not None:
            samples.append(value)
    if not samples:
        return {"alpha": point, "ci_low": None, "ci_high": None, "valid": 0}
    samples.sort()
    low_index = int(0.025 * (len(samples) - 1))
    high_index = int(0.975 * (len(samples) - 1))
    return {
        "alpha": point,
        "ci_low": round(samples[low_index], 4),
        "ci_high": round(samples[high_index], 4),
        "valid": len(samples),
    }
