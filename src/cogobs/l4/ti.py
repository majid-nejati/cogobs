"""شاخص تله. ti_raw برای آستانه، ti_geo برای اپراتور، ti_organic برای تلهٔ آلی."""
from __future__ import annotations

from dataclasses import dataclass

ORGANIC_A = 0.50


@dataclass(frozen=True)
class Stage:
    seeding: float = 0.30
    consolidation: float = 0.60


def index(grad_r: float, k_lock: float, h_barrier: float, a_sig: float) -> dict:
    exit_cost = round(min(1.0, max(0.0, k_lock * h_barrier)), 3)
    raw = round(grad_r * exit_cost * a_sig, 4)
    organic = round(grad_r * exit_cost * ORGANIC_A, 4)
    return {
        "grad_r": grad_r,
        "exit_cost": exit_cost,
        "a_signal": a_sig,
        "ti_raw": raw,
        "ti_organic": organic,
        "ti_geo": raw ** (1 / 3) if raw > 0 else 0.0,
        "organic_dominant": organic > raw,
    }


def stage(ti: float, s: Stage = Stage()) -> str:
    if ti >= s.consolidation:
        return "stabilization"
    if ti >= s.seeding:
        return "consolidation"
    return "seeding"
