"""محصول سطح IV: ضدّشناسایی و مقاومت (V10) با الزام E3."""
from __future__ import annotations

from collections.abc import Callable

from .product import MIN_OPS_PER_CLAIM, Claim

FAMILY = "V10"
TEXT = {
    "fa": "الگوی مقاومت/ضدّشناسایی با {n} عملیات و شاهد رفتاری",
    "ar": "نمط مقاومة/تخفٍّ بـ{n} عمليات ودليل سلوكي",
    "en": (
        "resistance / counter-detection pattern across "
        "{n} behaviourally-evidenced operations"
    ),
}
RANK = {
    "none": 0,
    "E0": 1,
    "E1": 2,
    "E2": 3,
    "E3": 4,
    "E4": 5,
    "E5": 6,
}


def build(
    traps: list[dict],
    hidden: set[str],
    lang: str,
    upg: Callable[[str, str], str],
) -> list[Claim]:
    if lang not in TEXT:
        raise ValueError(f"Unknown protection language: {lang!r}")
    operations: list[dict] = []
    for trap in traps:
        if lang not in trap.get("langs", []) or not trap["gate_clean"]:
            continue
        vectors = [
            vector
            for vector in trap["ready_vectors"]
            if vector.startswith(f"{FAMILY}.")
        ]
        if not vectors:
            continue
        visible = [vector for vector in vectors if vector not in hidden]
        if not visible:
            continue
        operations.append(
            {
                **trap,
                "evidence": upg(trap["evidence"], trap["operation_id"]),
                "_vecs": visible,
            }
        )
    if len(operations) < MIN_OPS_PER_CLAIM:
        return []
    weakest = min(
        operations, key=lambda operation: RANK.get(operation["evidence"], 0)
    )
    return [
        Claim(
            claim_id=f"c_prot_{len(operations)}_{lang}",
            text=TEXT[lang].format(n=len(operations)),
            archetype="protection:V10",
            vectors=sorted(
                {
                    vector
                    for operation in operations
                    for vector in operation["_vecs"]
                }
            ),
            operation_ids=[
                operation["operation_id"] for operation in operations
            ],
            evidence=weakest["evidence"],
            gate_clean=True,
            blocked_by=(
                None
                if RANK.get(weakest["evidence"], 0) >= 4
                else "بدون شاهد رفتاری (E3)"
            ),
        )
    ]
