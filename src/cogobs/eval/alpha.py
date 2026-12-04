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
    if type(iterations) is not int or iterations < 1:
        raise ValueError("iterations must be a positive integer")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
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


def report(
    codings: Sequence[Sequence[Hashable | None]],
    *,
    iterations: int = 500,
    seed: int = 13,
) -> dict[str, float | int | None]:
    """Return point alpha, bootstrap interval, and unit count."""
    result = bootstrap_alpha(codings, iterations=iterations, seed=seed)
    return {
        **result,
        "n_units": len(codings),
    }
