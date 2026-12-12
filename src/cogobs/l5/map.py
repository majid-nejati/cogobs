"""نقشهٔ شناختی: ادعا از گروه کهنالگو، فقط از تله‌های پاک و مستند."""
from __future__ import annotations

from collections import defaultdict

from .product import MIN_OPS_PER_CLAIM, Claim

TEXT = {
    "victimhood_consensus": (
        "الگوی قربانی‌انگاری جمعی با فشار اجماع در {n} عملیات تکرار شده"
    ),
    "sunk_cost_lock": "قفل هزینهٔ غرق‌شده در {n} عملیات با اصطکاک خروج بالا",
    "elite_betrayal": "روایت خیانت نخبگان همراه با تخریب منبع رقیب در {n} عملیات",
    "botnet_amplified": "الگوی هماهنگی خودکار با تقویت بوتی در {n} عملیات",
    "amcm_synthetic": "نشانهٔ تولید ماشینی با اعتماد کاذب در {n} عملیات",
    "framing_habit": "قاب‌بندی عادت‌ساز با استعارهٔ بیماری در {n} عملیات",
}
RANK = {"none": 0, "E0": 1, "E1": 2, "E2": 3}


def build(traps: list[dict], hidden: set[str]) -> list[Claim]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for trap in traps:
        archetype = trap["archetype"]["archetype"]
        if (
            archetype
            and archetype in TEXT
            and trap["gate_clean"]
            and trap["evidence"] != "none"
        ):
            groups[archetype].append(trap)

    claims: list[Claim] = []
    for archetype, operations in sorted(groups.items()):
        if len(operations) < MIN_OPS_PER_CLAIM:
            continue
        weakest = min(operations, key=lambda trap: RANK.get(trap["evidence"], 0))
        vectors = sorted(
            {
                vector
                for trap in operations
                for vector in trap["ready_vectors"]
                if vector not in hidden
            }
        )
        if not vectors:
            continue
        claims.append(
            Claim(
                claim_id=f"c_{archetype[:8]}_{len(operations)}",
                text=TEXT[archetype].format(n=len(operations)),
                archetype=archetype,
                vectors=vectors,
                operation_ids=[trap["operation_id"] for trap in operations],
                evidence=weakest["evidence"],
                gate_clean=all(trap["gate_clean"] for trap in operations),
                blocked_by=(
                    None
                    if weakest["evidence"] != "E0"
                    else "ضعیف‌ترین عملیات E0"
                ),
            )
        )
    return claims
