"""استخراج تاپل تله ⟨R,C,L,B⟩ از بردارها و تلمتری کانال. نسخه: 1

همهٔ نگاشت‌ها پروکسی‌اند و در بازبینی باید با پنل انسانی جایگزین شوند.
"""
from __future__ import annotations

from dataclasses import dataclass

VEL_REF = 6.0
SRC_REF = 5.0
REP_REF = 3.0
LAT_REF = 180.0


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _presence(vecs: set, ids: tuple) -> float:
    return sum(1 for vector_id in ids if vector_id in vecs) / len(ids)


@dataclass(frozen=True)
class Telemetry:
    docs_in_window: int
    distinct_sources: int
    mean_instances_per_doc: float
    median_gap_min: float
    friction_events: int


def reinforcement(vecs: set, telemetry: Telemetry) -> tuple[float, float, float]:
    """Return (I(R), D(C), ∇R)."""
    _ = vecs  # R and C are derived only from channel telemetry.
    i_r = _clamp(
        0.4 * min(1.0, telemetry.docs_in_window / VEL_REF)
        + 0.3 * min(1.0, telemetry.distinct_sources / SRC_REF)
        + 0.3 * min(1.0, telemetry.mean_instances_per_doc / REP_REF)
    )
    d_c = _clamp(
        0.7 * min(1.0, telemetry.median_gap_min / LAT_REF)
        + 0.3 * min(1.0, telemetry.friction_events / 5)
    )
    return round(i_r, 3), round(d_c, 3), round(_clamp(i_r / (1 + d_c)), 3)


def lock_in(vecs: set) -> float:
    return round(
        _clamp(
            0.35 * _presence(vecs, ("V13.1", "V13.2", "V13.4"))
            + 0.30 * _presence(vecs, ("V6.1", "V6.2", "V6.3"))
            + 0.20 * _presence(vecs, ("V12.2",))
            + 0.15 * _presence(vecs, ("V12.5",))
        ),
        3,
    )


def barrier(vecs: set) -> float:
    return round(
        _clamp(
            0.40 * _presence(vecs, ("V8.4", "V6.3"))
            + 0.30 * _presence(vecs, ("V12.2",))
            + 0.30 * _presence(vecs, ("V12.5",))
        ),
        3,
    )


def adversarial(vecs: set) -> float:
    return round(
        _clamp(
            0.40 * _presence(vecs, ("V13.1", "V13.4"))
            + 0.25 * _presence(vecs, ("V14.2", "V14.4"))
            + 0.20 * _presence(vecs, ("V13.2", "V10.4"))
            + 0.15 * _presence(vecs, ("V10.5",))
        ),
        3,
    )
