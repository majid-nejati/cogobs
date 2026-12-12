"""محصول سطح V: تقویت خودمختاری با معکوس‌سازی V3. الزام E4."""
from __future__ import annotations

from collections.abc import Callable

from .product import MIN_OPS_PER_CLAIM, Claim

FAMILY = "V3"
TEXT = {
    "fa": "اهرم تقویت خودمختاری بر پایهٔ تثبیت حافظه در {n} عملیات",
    "ar": "رافعة تعزيز الاستقلالية القائمة على تثبيت الذاكرة في {n} عمليات",
    "en": (
        "autonomy-enhancement lever grounded in memory consolidation "
        "across {n} operations"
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
        raise ValueError(f"Unknown autonomy language: {lang!r}")
    operations: list[dict] = []
    for trap in traps:
        if lang not in trap.get("langs", []) or not trap["gate_clean"]:
            continue
        vectors = [
            vector
            for vector in trap["ready_vectors"]
            if vector.startswith(f"{FAMILY}.") and vector not in hidden
        ]
        if not vectors:
            continue
        operations.append(
            {
                **trap,
                "evidence": upg(trap["evidence"], trap["operation_id"]),
                "_vecs": vectors,
            }
        )
    if len(operations) < MIN_OPS_PER_CLAIM:
        return []
    weakest = min(
        operations, key=lambda operation: RANK.get(operation["evidence"], 0)
    )
    return [
        Claim(
            claim_id=f"c_auto_{len(operations)}_{lang}",
            text=TEXT[lang].format(n=len(operations)),
            archetype="autonomy:V3",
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
                if RANK.get(weakest["evidence"], 0) >= 5
                else "بدون شاهد رفتاری تثبیت‌شده (E4)"
            ),
        )
    ]
