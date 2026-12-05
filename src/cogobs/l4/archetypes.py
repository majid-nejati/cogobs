"""تطبیق کهنالگو با شباهت جاکارد به امضای بردار."""
from __future__ import annotations

SIGNATURES = {
    "victimhood_consensus": {"V5.1", "V8.1"},
    "sunk_cost_lock": {"V12.2", "V12.5"},
    "elite_betrayal": {"V6.4", "V7.4"},
    "botnet_amplified": {"V13.1", "V13.4"},
    "amcm_synthetic": {"V14.2", "V14.4"},
    "framing_habit": {"V9.5", "V8.2"},
}
MIN_MATCH = 0.34


def match(vecs: set) -> dict:
    best, score = None, 0.0
    for name, signature in SIGNATURES.items():
        if not vecs:
            continue
        similarity = len(vecs & signature) / len(vecs | signature)
        if similarity > score:
            best, score = name, similarity
    if score < MIN_MATCH:
        return {"archetype": None, "score": round(score, 3)}
    return {"archetype": best, "score": round(score, 3)}
