"""زبان غالب عملیات. خوشهٔ L3 زبان‌مخلوط است، پس زبان باید مشتق شود."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping


def _lang_of(record: object) -> str | None:
    if not isinstance(record, Mapping):
        return None
    lang = record.get("lang")
    if not isinstance(lang, str) or not lang:
        return None
    return lang


def present(doc_ids: set[str], docs: Mapping[str, Mapping]) -> set[str]:
    return {
        lang
        for doc_id in doc_ids
        if (lang := _lang_of(docs.get(doc_id))) is not None
    }


def dominant(
    doc_ids: set[str],
    docs: Mapping[str, Mapping],
) -> tuple[str | None, bool]:
    """(زبان غالب، مختلط). مختلط = تساوی رأس."""
    counts = Counter(
        lang
        for doc_id in sorted(doc_ids)
        if (lang := _lang_of(docs.get(doc_id))) is not None
    )
    if not counts:
        return None, False
    top = counts.most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        return top[0][0], True
    return top[0][0], False
