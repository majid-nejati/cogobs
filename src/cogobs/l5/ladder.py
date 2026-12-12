"""نردبان شواهد. فقط تشخیص می‌دهد؛ چیزی تولید نمی‌کند."""
from __future__ import annotations

LEVELS = ("E0", "E1", "E2", "E3", "E4", "E5")
PRODUCT_MIN = {
    "map": "E1",
    "profile": "E1",
    "influence": "E2",
    "protection": "E3",
    "autonomy": "E4",
}


def present(trap: dict, exposure: dict, docs: dict) -> set[str]:
    """سطوح موجود از مصنوعات."""
    have: set[str] = set()
    doc_ids = set(trap.get("_docs", []))
    if doc_ids and all(
        docs.get(doc_id, {}).get("snapshot_hash") for doc_id in doc_ids
    ):
        have.add("E0")
    if len(trap.get("_sources", [])) >= 2:
        have.add("E1")
    if exposure.get(trap["operation_id"], {}).get("reach", 0) >= 1:
        have.add("E2")
    return have


def gaps(trap: dict, exposure: dict, docs: dict) -> dict:
    have = present(trap, exposure, docs)
    missing = [level for level in LEVELS[:3] if level not in have]
    highest = max((LEVELS.index(level) for level in have), default=-1)
    return {
        "operation_id": trap["operation_id"],
        "have": sorted(have),
        "next": missing[0] if missing else None,
        "blocked_products": [
            kind
            for kind, minimum in PRODUCT_MIN.items()
            if LEVELS.index(minimum) > highest
        ],
    }
