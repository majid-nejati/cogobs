"""نقشهٔ شناختی per زبان. ادعا فقط از تله‌های پاک، مستند و هم‌زبان."""
from __future__ import annotations

from collections import defaultdict

from .product import MIN_OPS_PER_CLAIM, Claim

TEXT = {
    "victimhood_consensus": {
        "fa": "الگوی قربانی‌انگاری جمعی با فشار اجماع در {n} عملیات تکرار شده",
        "ar": "نمط الضحية الجماعية مع ضغط الإجماع تكرر في {n} عمليات",
        "en": (
            "collective victimhood with consensus pressure repeated "
            "across {n} operations"
        ),
    },
    "sunk_cost_lock": {
        "fa": "قفل هزینهٔ غرق‌شده در {n} عملیات با اصطکاک خروج بالا",
        "ar": "قفل التكلفة الغارقة في {n} عمليات مع مقاومة عالية للخروج",
        "en": "sunk-cost lock across {n} operations with high exit friction",
    },
    "elite_betrayal": {
        "fa": "روایت خیانت نخبگان همراه با تخریب منبع رقیب در {n} عملیات",
        "ar": "رواية خيانة النخبة مع تشويه المصدر المنافس في {n} عمليات",
        "en": (
            "elite-betrayal narrative with rival-source discrediting "
            "in {n} operations"
        ),
    },
    "botnet_amplified": {
        "fa": "الگوی هماهنگی خودکار با تقویت بوتی در {n} عملیات",
        "ar": "نمط تنسيق آلي مع تعزيز بوتي في {n} عمليات",
        "en": "automated coordination with bot amplification in {n} operations",
    },
    "amcm_synthetic": {
        "fa": "نشانهٔ تولید ماشینی با اعتماد کاذب در {n} عملیات",
        "ar": "مؤشر إنتاج آلي بثقة زائفة في {n} عمليات",
        "en": "machine-generated signal with false confidence in {n} operations",
    },
    "framing_habit": {
        "fa": "قاب‌بندی عادت‌ساز با استعارهٔ بیماری در {n} عملیات",
        "ar": "تأطير مُعتاد باستعارة المرض في {n} عمليات",
        "en": "habitual framing via disease metaphor in {n} operations",
    },
}
RANK = {"none": 0, "E0": 1, "E1": 2, "E2": 3}


def eligible(trap: dict, lang: str) -> bool:
    archetype = trap["archetype"]["archetype"]
    return (
        archetype in TEXT
        and lang in TEXT[archetype]
        and trap["gate_clean"]
        and trap["evidence"] != "none"
        and lang in trap.get("langs", [])
    )


def build(traps: list[dict], hidden: set[str], lang: str) -> list[Claim]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for trap in traps:
        if eligible(trap, lang):
            groups[trap["archetype"]["archetype"]].append(trap)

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
                claim_id=f"c_{archetype[:8]}_{len(operations)}_{lang}",
                text=TEXT[archetype][lang].format(n=len(operations)),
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
