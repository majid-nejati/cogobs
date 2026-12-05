"""Stage transitions with hysteresis. Version: 1.

Advancement requires repeated readings above the threshold plus a margin;
regression requires repeated readings below the threshold minus a margin.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

LADDER = ("seeding", "consolidation", "stabilization")


@dataclass(frozen=True)
class StagePolicy:
    seeding: float = 0.30
    consolidation: float = 0.60
    margin: float = 0.05
    up_runs: int = 3
    down_runs: int = 3

    def validate(self) -> None:
        if not 0 < self.seeding < self.consolidation < 1:
            raise ValueError("آستانه‌ها باید صعودی و در (۰,۱) باشند")
        if not math.isfinite(self.margin) or self.margin <= 0:
            raise ValueError("margin باید مثبت باشد")
        if (
            type(self.up_runs) is not int
            or type(self.down_runs) is not int
            or self.up_runs < 1
            or self.down_runs < 1
        ):
            raise ValueError("تکرارها باید ≥ ۱ باشند")

    @classmethod
    def from_cfg(cls, cfg: dict) -> StagePolicy:
        l4_cfg = cfg.get("l4", {})
        values = {
            key: value
            for key, value in l4_cfg.items()
            if key in cls.__dataclass_fields__
        }
        if "stage_margin" in l4_cfg:
            values["margin"] = l4_cfg["stage_margin"]
        policy = cls(**values)
        policy.validate()
        return policy


def initial(ti: float, policy: StagePolicy) -> str:
    if ti >= policy.consolidation:
        return "stabilization"
    if ti >= policy.seeding:
        return "consolidation"
    return "seeding"


def advance(
    current: str,
    ti: float,
    up: int,
    down: int,
    policy: StagePolicy,
) -> tuple[str, int, int, str]:
    """Return stage, upward/downward counters, and transition reason."""
    index = LADDER.index(current)

    up_gate = policy.consolidation
    down_gate = policy.seeding if index == 1 else policy.consolidation

    if index < len(LADDER) - 1 and ti >= up_gate + policy.margin:
        up += 1
        down = 0
        if up >= policy.up_runs:
            return LADDER[index + 1], 0, 0, f"صعود پایدار ({up} قرائت)"
        return current, up, down, f"در انتظار صعود ({up}/{policy.up_runs})"

    if index > 0 and ti <= down_gate - policy.margin:
        down += 1
        up = 0
        if down >= policy.down_runs:
            return LADDER[index - 1], 0, 0, f"نزول پایدار ({down} قرائت)"
        return current, up, down, f"در انتظار نزول ({down}/{policy.down_runs})"

    return current, 0, 0, "در ناحیهٔ مرده"
