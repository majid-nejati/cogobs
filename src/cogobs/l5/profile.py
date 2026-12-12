"""محصول پروفایل: یک ادعا per بردار، فقط با U کافی و دروازهٔ پاک."""
from __future__ import annotations

from .process import PROCESSES, weights
from .product import Claim

FAMILIES = ("V4", "V12")
TEXT = {
    "fa": "بردار {v} با عدم‌قطعیت پایین، عمدتاً فرایند «{p}» را هدف می‌گیرد",
    "ar": "المتجه {v} بعدم يقين منخفض يستهدف أساساً عملية «{p}»",
    "en": "vector {v} with low uncertainty primarily targets process «{p}»",
}


def build(
    traps: list[dict],
    hidden: set[str],
    u_map: dict,
    lang: str,
    minimum: float,
) -> list[Claim]:
    if lang not in TEXT:
        raise ValueError(f"Unknown profile language: {lang!r}")
    out: list[Claim] = []
    seen: set[str] = set()
    for trap in traps:
        if not trap["gate_clean"] or lang not in trap.get("langs", []):
            continue
        for vector in trap["ready_vectors"]:
            if (
                vector in hidden
                or vector in seen
                or vector.split(".", 1)[0] not in FAMILIES
            ):
                continue
            uncertainty = u_map.get(vector, {}).get("u")
            if uncertainty is None or uncertainty < minimum:
                continue
            seen.add(vector)
            process_weights = weights(vector)
            top = max(process_weights, key=process_weights.get)
            out.append(
                Claim(
                    claim_id=f"c_{vector.replace('.', '_')}_{lang}",
                    text=TEXT[lang].format(v=vector, p=PROCESSES[top]),
                    archetype=f"profile:{vector}",
                    vectors=[vector],
                    operation_ids=[trap["operation_id"]],
                    evidence=trap["evidence"],
                    gate_clean=True,
                    blocked_by=(
                        None
                        if trap["evidence"] != "E0"
                        else "تنها شاهد E0"
                    ),
                )
            )
    return sorted(out, key=lambda claim: claim.vectors[0])
