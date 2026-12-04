from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from cogobs.calib.policy import confidence_decision
from cogobs.normalize import search as normalize_search

from .gates import GateBoard


@dataclass(frozen=True)
class Coding:
    vector: str
    confidence: float
    method: str
    decision: Literal["negative", "abstain", "positive"]
    abstained: bool
    gate_state: str


class Cascade:
    def __init__(self, knn, llm, gates: GateBoard, config: dict):
        self.knn = knn
        self.llm = llm
        self.gates = gates
        self.config = config

    def classify(self, lang: str, text: str, mode: str = "normal") -> list[Coding]:
        from . import rules

        candidates: dict[str, tuple[float, str]] = {}
        normalized_text = normalize_search(lang, text)
        for hit in rules.apply(normalized_text):
            previous = candidates.get(hit.vector)
            if previous is None or hit.weight > previous[0]:
                candidates[hit.vector] = (hit.weight, "rule")
        for neighbor in self.knn.top(lang, text, k=5):
            previous = candidates.get(neighbor.vector)
            if previous is None or neighbor.sim > previous[0]:
                candidates[neighbor.vector] = (neighbor.sim, "knn")
        if not candidates:
            return []

        floor, ceiling = self._thresholds(lang, mode)
        if any(floor < score < ceiling for score, _ in candidates.values()):
            llm_scores = self.llm.classify(lang, text, sorted(candidates))
            for vector, score in llm_scores.items():
                previous = candidates.get(vector)
                if previous is None or score > previous[0]:
                    candidates[vector] = (score, "llm")

        codings = []
        for vector, (confidence, method) in sorted(
            candidates.items(), key=lambda item: (-item[1][0], item[0])
        ):
            decision = confidence_decision(confidence, self.config, mode=mode, lang=lang)
            codings.append(
                Coding(
                    vector=vector,
                    confidence=round(confidence, 3),
                    method=method,
                    decision=decision,
                    abstained=decision == "abstain",
                    gate_state=self.gates.state(vector, lang),
                )
            )
        return codings

    def _thresholds(self, lang: str, mode: str) -> tuple[float, float]:
        from cogobs.config import thresholds_for

        return thresholds_for(self.config, lang, mode)
