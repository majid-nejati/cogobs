"""سطح شواهد E0/E1 از مصنوعات. بالاتر از E1 نداریم."""
from __future__ import annotations

from collections.abc import Mapping

LEVELS = ("none", "E0", "E1")


def level(
    doc_ids: set[str],
    sources: set[str],
    docs: Mapping[str, Mapping],
) -> str:
    if not doc_ids:
        return "none"
    for doc_id in doc_ids:
        record = docs.get(doc_id)
        if not isinstance(record, Mapping):
            return "none"
        snapshot = record.get("snapshot_hash")
        if not isinstance(snapshot, str) or not snapshot:
            return "none"
    if len(sources) >= 2:
        return "E1"
    return "E0"


def rank(lv: str) -> int:
    try:
        return LEVELS.index(lv)
    except ValueError as error:
        raise ValueError(f"Unknown evidence level: {lv!r}") from error


def meets(lv: str, minimum: str) -> bool:
    return rank(lv) >= rank(minimum)
