from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

GateState = Literal["unverified", "closed", "edge", "open"]
ALPHA_MIN = 0.67
U_P_GIVEN_V_MIN = 0.70


@dataclass(frozen=True)
class Gate:
    vector: str
    lang: str
    alpha: float | None = None
    ci_low: float | None = None
    ci_high: float | None = None
    verified: bool = True
    state_override: str | None = None
    u_p_given_v: float | None = None

    def __post_init__(self) -> None:
        if not self.vector or self.lang not in {"fa", "ar", "en"}:
            raise ValueError("Gate requires a vector ID and supported language")
        for value in (self.alpha, self.ci_low, self.ci_high, self.u_p_given_v):
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value <= 1
            ):
                raise ValueError("Gate alpha and confidence bounds must be in [0, 1]")
        if (
            self.ci_low is not None
            and self.ci_high is not None
            and self.ci_low > self.ci_high
        ):
            raise ValueError("Gate confidence interval is reversed")
        if self.state_override not in (None, "unverified", "closed", "edge", "open"):
            raise ValueError(f"Invalid gate state: {self.state_override}")

    @property
    def state(self) -> GateState:
        if (
            not self.verified
            or self.state_override == "unverified"
            or self.alpha is None
            or self.u_p_given_v is None
            or self.ci_low is None
        ):
            return "unverified"
        if (
            self.state_override == "closed"
            or self.alpha < ALPHA_MIN
            or self.u_p_given_v < U_P_GIVEN_V_MIN
        ):
            return "closed"
        if self.state_override == "edge":
            return "edge"
        if self.state_override not in (None, "open", "edge", "closed", "unverified"):
            return "unverified"
        if self.ci_low is not None and self.ci_low < ALPHA_MIN:
            return "edge"
        return "open"


class GateBoard:
    def __init__(
        self,
        gates: list[Gate] | None = None,
        alpha_min: float = ALPHA_MIN,
        u_p_given_v_min: float = U_P_GIVEN_V_MIN,
    ):
        if not 0 <= alpha_min <= 1 or not 0 <= u_p_given_v_min <= 1:
            raise ValueError("Gate thresholds must be between 0 and 1")
        self.alpha_min = alpha_min
        self.u_p_given_v_min = u_p_given_v_min
        self._gates = {}
        for gate in gates or []:
            key = (gate.vector, gate.lang)
            if key in self._gates:
                raise ValueError(f"Duplicate calibration gate: {gate.vector}/{gate.lang}")
            self._gates[key] = gate

    @classmethod
    def from_file(
        cls,
        path: str | Path,
        alpha_min: float = ALPHA_MIN,
        u_p_given_v_min: float = U_P_GIVEN_V_MIN,
    ) -> GateBoard:
        gate_path = Path(path)
        if not gate_path.is_file():
            return cls(
                alpha_min=alpha_min,
                u_p_given_v_min=u_p_given_v_min,
            )
        raw = json.loads(gate_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            entries = raw.get("gates", [])
        else:
            entries = raw
        if not isinstance(entries, list):
            raise TypeError(f"Gate file must contain a list of gates: {gate_path}")
        gates: list[Gate] = []
        for item in entries:
            if not isinstance(item, dict):
                raise TypeError(f"Gate entries must be objects: {gate_path}")
            vector, lang = item.get("vector"), item.get("lang")
            if (
                not isinstance(vector, str)
                or not isinstance(lang, str)
                or lang not in {"fa", "ar", "en"}
            ):
                raise ValueError(f"Invalid gate vector or language: {item}")
            alpha = item.get("alpha")
            u_p_given_v = item.get("u_p_given_v")
            ci = item.get("ci", {})
            if alpha is not None and (
                isinstance(alpha, bool)
                or not isinstance(alpha, (int, float))
                or not math.isfinite(alpha)
                or not 0 <= alpha <= 1
            ):
                raise ValueError(f"Invalid alpha for {vector}/{lang}")
            if u_p_given_v is not None and (
                isinstance(u_p_given_v, bool)
                or not isinstance(u_p_given_v, (int, float))
                or not math.isfinite(u_p_given_v)
                or not 0 <= u_p_given_v <= 1
            ):
                raise ValueError(f"Invalid u_p_given_v for {vector}/{lang}")
            if ci is None:
                ci = {}
            if not isinstance(ci, dict):
                raise TypeError(f"Invalid confidence interval for {vector}/{lang}")
            low, high = ci.get("low"), ci.get("high")
            for value in (low, high):
                if value is not None and (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or not 0 <= value <= 1
                ):
                    raise ValueError(f"Invalid confidence interval for {vector}/{lang}")
            if low is not None and high is not None and low > high:
                raise ValueError(f"Reversed confidence interval for {vector}/{lang}")
            state = item.get("state")
            if state is not None and state not in {"unverified", "closed", "edge", "open"}:
                raise ValueError(f"Invalid gate state for {vector}/{lang}: {state}")
            verified = item.get("verified", True)
            if type(verified) is not bool:
                raise ValueError(f"Invalid verified flag for {vector}/{lang}")
            gates.append(
                Gate(
                    vector=vector,
                    lang=lang,
                    alpha=float(alpha) if alpha is not None else None,
                    ci_low=float(low) if low is not None else None,
                    ci_high=float(high) if high is not None else None,
                    verified=verified,
                    state_override=state,
                    u_p_given_v=(
                        float(u_p_given_v) if u_p_given_v is not None else None
                    ),
                )
            )
        return cls(gates, alpha_min, u_p_given_v_min)

    def get(self, vector: str, lang: str) -> Gate:
        gate = self._gates.get((vector, lang))
        if gate is None:
            return Gate(vector=vector, lang=lang, verified=False)
        return gate

    def state(self, vector: str, lang: str) -> GateState:
        gate = self.get(vector, lang)
        if (
            not gate.verified
            or gate.alpha is None
            or gate.u_p_given_v is None
            or gate.ci_low is None
            or gate.state_override == "unverified"
        ):
            return "unverified"
        if (
            gate.state_override == "closed"
            or gate.alpha < self.alpha_min
            or gate.u_p_given_v < self.u_p_given_v_min
        ):
            return "closed"
        if gate.state_override == "edge":
            return "edge"
        if gate.ci_low is not None and gate.ci_low < self.alpha_min:
            return "edge"
        return "open"

    def allows(self, vector: str, lang: str) -> bool:
        return self.state(vector, lang) == "open"
