"""ضریب عدم‌قطعیت U(P|V) = 1 − H(P|V)/H(P). نسخه: 1

تفسیر: بردار چقدر فرایند را یکتا می‌کند. U بالا = اشاره به فرایندهای کم.
هشدار: این نگاشت پروکسی است، نه کدگذاری انسانی.
"""
from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable

MIN_N = 10


def entropy(counts: dict) -> float:
    total = sum(counts.values())
    if total <= 0:
        return 0.0
    return -sum(
        (count / total) * math.log(count / total)
        for count in counts.values()
        if count > 0
    )


def u_p_given_v(
    vectors: list[str],
    weights_of: Callable[[str], dict[int, float]],
) -> dict[str, dict]:
    """vectors: بردارهای مشاهده‌شده per نمونه. خروجی per بردار."""
    seen = Counter(vectors)
    process_mass = {
        process: sum(
            seen[vector] * weights_of(vector).get(process, 0.0) for vector in seen
        )
        for process in range(1, 7)
    }
    h_p = entropy(process_mass)
    out: dict[str, dict] = {}
    for vector, count in seen.items():
        weights = weights_of(vector)
        if count < MIN_N:
            uncertainty = None
        elif h_p == 0:
            # H(P)=0 → corpus collapses to one process; peaked V → U=1
            uncertainty = 1.0 if entropy(weights) == 0.0 else 0.0
        else:
            uncertainty = round(1 - entropy(weights) / h_p, 3)
        out[vector] = {"u": uncertainty, "n": count}
    return out


def passes(u: float | None, minimum: float) -> bool:
    return u is not None and u >= minimum
