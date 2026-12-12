"""محصول طرح نفوذ: V5/V6 با الزام E2."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable

from .product import MIN_OPS_PER_CLAIM, Claim

FAMILIES = ("V5", "V6")
TEXT = {
    "fa": "طرح نفوذ مبتنی بر «{a}» با {n} عملیات مستند به مواجهه",
    "ar": "مخطط تأثير قائم على «{a}» بـ{n} عمليات موثقة بالتعرض",
    "en": (
        "influence scheme built on «{a}» across "
        "{n} exposure-documented operations"
    ),
}
LABEL = {
    "fa": {"V5": "هیجان و احساس", "V6": "هویت و تعلق"},
    "ar": {"V5": "العاطفة", "V6": "الهوية والانتماء"},
    "en": {"V5": "emotion", "V6": "identity and belonging"},
}
RANK = {"none": 0, "E0": 1, "E1": 2, "E2": 3}


def build(
    traps: list[dict],
    hidden: set[str],
    lang: str,
    upg: Callable[[str, str], str],
) -> list[Claim]:
    if lang not in TEXT:
        raise ValueError(f"Unknown influence language: {lang!r}")
    groups: dict[str, list[dict]] = defaultdict(list)
    for trap in traps:
        if lang not in trap.get("langs", []) or not trap["gate_clean"]:
            continue
        families = {
            vector.split(".", 1)[0] for vector in trap["ready_vectors"]
        } & set(FAMILIES)
        if not families:
            continue
        upgraded = {
            **trap,
            "evidence": upg(trap["evidence"], trap["operation_id"]),
        }
        for family in families:
            groups[family].append(upgraded)

    claims: list[Claim] = []
    for family, operations in sorted(groups.items()):
        if len(operations) < MIN_OPS_PER_CLAIM:
            continue
        vectors = sorted(
            {
                vector
                for trap in operations
                for vector in trap["ready_vectors"]
                if vector not in hidden and vector.startswith(f"{family}.")
            }
        )
        if not vectors:
            continue
        weakest = min(
            operations, key=lambda trap: RANK.get(trap["evidence"], 0)
        )
        claims.append(
            Claim(
                claim_id=f"c_inf_{family}_{len(operations)}_{lang}",
                text=TEXT[lang].format(
                    a=LABEL[lang][family], n=len(operations)
                ),
                archetype=f"influence:{family}",
                vectors=vectors,
                operation_ids=[trap["operation_id"] for trap in operations],
                evidence=weakest["evidence"],
                gate_clean=True,
                blocked_by=(
                    None
                    if RANK.get(weakest["evidence"], 0) >= 3
                    else "بدون دادهٔ مواجهه (E2)"
                ),
            )
        )
    return claims
