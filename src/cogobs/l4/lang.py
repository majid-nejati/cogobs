"""زبان غالب عملیات. خوشهٔ L3 زبان‌مخلوط است، پس زبان باید مشتق شود."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping


def present(doc_ids: set[str], docs: Mapping[str, Mapping]) -> set[str]:
    return {
        record["lang"]
        for doc_id in doc_ids
        if (record := docs.get(doc_id)) is not None and "lang" in record
    }


def dominant(
    doc_ids: set[str],
    docs: Mapping[str, Mapping],
) -> tuple[str | None, bool]:
    """(زبان غالب، مختلط). مختلط = تساوی رأس."""
    counts = Counter(
        record["lang"]
        for doc_id in sorted(doc_ids)
        if (record := docs.get(doc_id)) is not None and "lang" in record
    )
    if not counts:
        return None, False
    top = counts.most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        return top[0][0], True
    return top[0][0], False
