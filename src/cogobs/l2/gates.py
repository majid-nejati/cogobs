"""Fail-closed Krippendorff gates with labeled family inheritance."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ALPHA_MIN = 0.67
DEFAULT_MIN_SUPPORT = 15
_RANK = {"unverified": 0, "closed": 1, "edge": 2, "open": 3}


@dataclass(frozen=True)
class Gate:
    family: str
    lang: str
    alpha: float | None
    ci_low: float | None = None
    ci_high: float | None = None
    scope: str = "family"
    vector: str | None = None
    support: int = 0
    state_override: str | None = None
    derived: str | None = None  # "family" = شاهد از خانواده قرضی

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.vector or self.family, self.lang, self.scope)

    @property
    def state(self) -> str:
        return _state(self, ALPHA_MIN, DEFAULT_MIN_SUPPORT)


def _state(gate: Gate, alpha_min: float, min_support: int) -> str:
    if gate.state_override == "unverified":
        return "unverified"
    if gate.alpha is None or gate.support < min_support:
        state = "unverified"
    elif gate.alpha < alpha_min:
        state = "closed"
    elif gate.ci_low is None or gate.ci_low < alpha_min:
        state = "edge"
    else:
        state = "open"

    if gate.state_override in _RANK and _RANK[gate.state_override] < _RANK[state]:
        return gate.state_override
    return state


class GateBoard:
    def __init__(
        self,
        gates=(),
        *,
        alpha_min: float = ALPHA_MIN,
        min_support: int = DEFAULT_MIN_SUPPORT,
    ):
        if not math.isfinite(alpha_min) or not 0 <= alpha_min <= 1:
            raise ValueError("alpha_min must be finite and between 0 and 1")
        if type(min_support) is not int or min_support < 0:
            raise ValueError("min_support must be a non-negative integer")
        self.alpha_min = alpha_min
        self.min_support = min_support
        self._f: dict[tuple[str, str], Gate] = {}
        self._v: dict[tuple[str, str], Gate] = {}
        for gate in gates:
            if gate.scope == "family":
                key = (gate.family, gate.lang)
                target = self._f
            elif gate.scope == "vector" and gate.vector:
                key = (gate.vector, gate.lang)
                target = self._v
            else:
                raise ValueError(f"Invalid gate scope or missing vector: {gate.key}")
            if key in target:
                raise ValueError(f"Duplicate gate: {key}")
            target[key] = gate

    def _state(self, gate: Gate) -> str:
        return _state(gate, self.alpha_min, self.min_support)

    def resolve(self, vector: str, lang: str) -> tuple[str, str]:
        """Return (state, source): exact, inherited, or none."""
        own = self._v.get((vector, lang))
        if own:
            return self._state(own), "exact"
        family = vector.split(".", 1)[0]
        inherited = self._f.get((family, lang))
        if inherited:
            return self._state(inherited), "inherited"
        return "unverified", "none"

    def state(self, vector: str, lang: str) -> str:
        return self.resolve(vector, lang)[0]

    def allows(self, vector: str, lang: str) -> bool:
        """Exclude only closed gates; production acceptance requires ``open``."""
        return self.state(vector, lang) != "closed"

    def degraded(self, vector: str, lang: str) -> bool:
        return self.state(vector, lang) in ("edge", "unverified")

    def product_ready(
        self, vector: str, lang: str, *, strict: bool = False
    ) -> bool:
        """پذیرش محصول: شاهد دقیق باز لازم است.

        ``strict=True`` شاهد قرضی از خانواده را هم رد می‌کند.
        """
        state, source = self.resolve(vector, lang)
        if state != "open" or source != "exact":
            return False
        if strict:
            gate = self._v.get((vector, lang))
            return gate is not None and gate.derived is None
        return True

    def closed_families(self, lang: str) -> set[str]:
        return {
            family
            for (family, gate_lang), gate in self._f.items()
            if gate_lang == lang and self._state(gate) == "closed"
        }

    def as_report(self) -> dict[str, str]:
        report = {
            f"{gate.family}|{gate.lang}": self._state(gate)
            for gate in self._f.values()
        }
        report.update(
            {
                f"{gate.vector}|{gate.lang}": self._state(gate)
                for gate in self._v.values()
            }
        )
        return report

    @classmethod
    def from_file(
        cls,
        path: str | Path,
        *,
        alpha_min: float = ALPHA_MIN,
        min_support: int = DEFAULT_MIN_SUPPORT,
    ) -> GateBoard:
        file_path = Path(path)
        if not file_path.exists():
            return cls([], alpha_min=alpha_min, min_support=min_support)
        raw = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("gates"), list):
            entries = raw["gates"]
        elif isinstance(raw, dict):
            entries = list(raw.values())
        else:
            raise TypeError("Gate file must contain a mapping or a gates list")

        gates = []
        for entry in entries:
            if not isinstance(entry, dict):
                raise TypeError("Each gate entry must be an object")
            if entry.get("alpha") is not None:
                gates.append(_parse_gate(entry))
        return cls(gates, alpha_min=alpha_min, min_support=min_support)


def _parse_gate(entry: Any) -> Gate:
    if not isinstance(entry, dict):
        raise TypeError("Each gate entry must be an object")

    vector = entry.get("vector")
    family = entry.get("family")
    if not family and isinstance(vector, str):
        family = vector.split(".", 1)[0]
    lang = entry.get("lang")
    scope = entry.get("scope", "vector" if vector else "family")
    if not isinstance(family, str) or not family:
        raise ValueError("Gate family must be a non-empty string")
    if not isinstance(lang, str) or not lang:
        raise ValueError("Gate lang must be a non-empty string")
    if scope not in ("family", "vector"):
        raise ValueError(f"Unknown gate scope: {scope}")
    if scope == "vector" and (not isinstance(vector, str) or not vector):
        raise ValueError("Vector-scoped gate requires a vector")

    alpha = _optional_number(entry.get("alpha"), "alpha")
    ci = entry.get("ci")
    if isinstance(ci, dict):
        ci_low = ci.get("low")
        ci_high = ci.get("high")
    elif isinstance(ci, list) and len(ci) == 2:
        ci_low, ci_high = ci
    elif ci is None:
        ci_low = entry.get("ci_low")
        ci_high = entry.get("ci_high")
    else:
        raise ValueError("Gate ci must be a two-value list or an object")

    ci_low = _optional_number(ci_low, "ci_low")
    ci_high = _optional_number(ci_high, "ci_high")
    support = entry.get("support", entry.get("n_units", 0))
    if isinstance(support, bool) or not isinstance(support, int) or support < 0:
        raise ValueError("Gate support must be a non-negative integer")

    override = entry.get("state_override", entry.get("state"))
    if entry.get("verified") is False:
        override = "unverified"
    if override is not None and override not in _RANK:
        override = "unverified"

    derived = entry.get("derived")
    if derived not in (None, "family"):
        raise ValueError(f"Unknown gate derivation: {derived}")

    return Gate(
        family=family,
        lang=lang,
        alpha=alpha,
        ci_low=ci_low,
        ci_high=ci_high,
        scope=scope,
        vector=vector,
        support=support,
        state_override=override,
        derived=derived,
    )


def _optional_number(value: Any, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"Gate {name} must be a number or null")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"Gate {name} must be finite")
    return number
