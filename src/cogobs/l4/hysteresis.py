"""سیزرتسیس η = E_construct / E_dismantle با بازهٔ بوت‌استرپ."""
from __future__ import annotations

import random

BOOT = 500
MIN_PAIRS = 5


def _ratio(construct: list[float], dismantle: list[float]) -> float | None:
    mean_construct = sum(construct) / len(construct)
    mean_dismantle = sum(dismantle) / len(dismantle)
    return round(mean_construct / mean_dismantle, 3) if mean_dismantle else None


def estimate(
    construct: list[float],
    dismantle: list[float],
    seed: int = 20260203,
) -> dict:
    n = min(len(construct), len(dismantle))
    if n < MIN_PAIRS:
        return {
            "eta": None,
            "ci_low": None,
            "ci_high": None,
            "hysteretic": None,
            "n": n,
        }
    sample_n = len(construct)

    point = _ratio(construct, dismantle)
    if point is None:
        return {
            "eta": None,
            "ci_low": None,
            "ci_high": None,
            "hysteretic": None,
            "n": sample_n,
        }

    rng = random.Random(seed)
    values = []
    for _ in range(BOOT):
        ratio = _ratio(
            [rng.choice(construct) for _ in construct],
            [rng.choice(dismantle) for _ in dismantle],
        )
        if ratio is not None:
            values.append(ratio)
    if not values:
        return {
            "eta": None,
            "ci_low": None,
            "ci_high": None,
            "hysteretic": None,
            "n": sample_n,
        }

    values.sort()
    low, high = values[int(0.025 * len(values))], values[int(0.975 * len(values))]
    return {
        "eta": point,
        "ci_low": round(low, 3),
        "ci_high": round(high, 3),
        "hysteretic": low > 1.0,
        "n": sample_n,
    }
