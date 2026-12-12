"""اصلاح هم‌خطی با انقباض ریج. همبستگی بالا → مؤلفه‌ها به میانگین نزدیک می‌شوند."""
from __future__ import annotations

import math

MAX_SHRINK = 0.60
ONSET_R = 0.30


def factor(max_abs_r: float) -> float:
    if (
        not math.isfinite(max_abs_r)
        or max_abs_r <= ONSET_R
    ):
        return 0.0
    span = 1.0 - ONSET_R
    return min(MAX_SHRINK, (max_abs_r - ONSET_R) / span * MAX_SHRINK)


def shrink(values: list[float], lam: float) -> list[float]:
    if not values:
        return []
    if not math.isfinite(lam) or lam <= 0:
        return [round(value, 4) for value in values]
    mean = sum(values) / len(values)
    if lam >= 1:
        return [round(mean, 4) for _ in values]
    weight = 1.0 - lam
    return [round(mean + weight * (value - mean), 4) for value in values]
