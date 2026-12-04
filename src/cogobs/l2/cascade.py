from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite

from cogobs import normalize

from . import rules
from .gates import GateBoard
from .knn import KNN_ACCEPT

CASCADE_VERSION = "4"
RULE_MIN_HITS = 2
RULE_MIN_WEIGHT = 0.7
LLM_CANDIDATES = 4
FAMILIES = (
    "V1",
    "V2",
    "V3",
    "V4",
    "V5",
    "V6",
    "V7",
    "V8",
    "V9",
    "V10",
    "V11",
    "V12",
    "V13",
    "V14",
)


@dataclass
class Coding:
    vector: str
    family: str
    p_raw: float
    p_calibrated: float
    method: str
    abstained: bool
    strong: bool
    gate: str
    gate_source: str
    degraded: bool
    visible: bool


class Cascade:
    def __init__(
        self,
        knn,
        llm,
        calibrators,
        gates: GateBoard,
        floor: float,
        ceiling: float = 0.70,
        families: tuple[str, ...] = FAMILIES,
    ):
        if (
            isinstance(floor, bool)
            or not isinstance(floor, (int, float))
            or isinstance(ceiling, bool)
            or not isinstance(ceiling, (int, float))
            or not isfinite(floor)
            or not isfinite(ceiling)
            or not 0 <= floor < ceiling <= 1
        ):
            raise ValueError("floor and ceiling must satisfy 0 <= floor < ceiling <= 1")
        if not families or any(not isinstance(family, str) or not family for family in families):
            raise ValueError("families must contain non-empty strings")
        if len(set(families)) != len(families):
            raise ValueError("families must not contain duplicates")
        self.knn = knn
        self.llm = llm
        self.cal = calibrators
        self.gates = gates
        self.floor = float(floor)
        self.ceiling = float(ceiling)
        self.families = families

    def _raw(self, lang: str, text: str) -> list[tuple[str, float, str]]:
        normalized = normalize.search(lang, text)
        raw: list[tuple[str, float, str]] = []
        hits = rules.apply(normalized)
        for family in self.families:
            family_hits = [
                hit for hit in hits if hit.vector.startswith(family + ".")
            ]
            if (
                len(family_hits) >= RULE_MIN_HITS
                and family_hits[0].weight >= RULE_MIN_WEIGHT
            ):
                probability = min(0.92, 0.5 + 0.14 * len(family_hits))
                raw.append((family_hits[0].vector, probability, "rule"))

        if len(raw) < len(self.families):
            for neighbor in self.knn.top(lang, normalized, k=3):
                if (
                    neighbor.sim >= KNN_ACCEPT
                    and all(neighbor.vector != vector for vector, _, _ in raw)
                ):
                    probability = min(0.90, 0.4 + 0.6 * neighbor.sim)
                    raw.append((neighbor.vector, probability, "knn"))

        candidates = [
            neighbor.vector
            for neighbor in self.knn.top(lang, normalized, k=LLM_CANDIDATES)
        ]
        if candidates:
            for vector, probability in self.llm.classify(
                lang, normalized, candidates
            ).items():
                if all(vector != candidate for candidate, _, _ in raw):
                    raw.append((vector, probability, "llm"))
        return raw

    def code(self, lang: str, text: str) -> tuple[list[Coding], set[str]]:
        output: list[Coding] = []
        dropped: set[str] = set()
        for vector, probability, method in self._raw(lang, text):
            family = vector.split(".", 1)[0]
            state, source = self.gates.resolve(vector, lang)
            if state == "closed":
                dropped.add(family)
            calibrated = self.cal.apply(family, lang, probability)
            output.append(
                Coding(
                    vector=vector,
                    family=family,
                    p_raw=round(probability, 3),
                    p_calibrated=calibrated,
                    method=method,
                    abstained=calibrated < self.floor,
                    strong=calibrated >= self.ceiling,
                    gate=state,
                    gate_source=source,
                    degraded=self.gates.degraded(vector, lang),
                    visible=state != "closed",
                )
            )
        output.sort(key=lambda coding: (-coding.p_calibrated, coding.vector))
        return output, dropped

    def as_record(self, item_id: str, lang: str, text: str) -> dict:
        codings, dropped = self.code(lang, text)
        return {
            "item_id": item_id,
            "lang": lang,
            "cascade_version": CASCADE_VERSION,
            "rules_version": rules.RULES_VERSION,
            "floor": self.floor,
            "ceiling": self.ceiling,
            "codings": [asdict(coding) for coding in codings],
            "abstained": all(coding.abstained for coding in codings)
            if codings
            else True,
            "accepted": [
                coding.vector
                for coding in codings
                if not coding.abstained and coding.visible
            ],
            "strong": [
                coding.vector for coding in codings if coding.strong and coding.visible
            ],
            "product_ready": [
                coding.vector
                for coding in codings
                if coding.strong
                and coding.visible
                and self.gates.product_ready(coding.vector, lang)
            ],
            "hidden": [
                coding.vector for coding in codings if not coding.visible
            ],
            "gated_out": sorted(dropped),
            "degraded": any(coding.degraded for coding in codings),
        }
