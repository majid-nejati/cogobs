from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping


def link_by_vector(rows: Iterable[Mapping[str, object]]) -> dict[str, dict[str, list[str]]]:
    linked: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for number, row in enumerate(rows, start=1):
        vector, lang, unit_id = row.get("vector"), row.get("lang"), row.get("unit_id")
        if not all(isinstance(value, str) and value for value in (vector, lang, unit_id)):
            raise ValueError(f"Row {number} needs non-empty vector, lang, and unit_id strings")
        if lang not in {"fa", "ar", "en"}:
            raise ValueError(f"Row {number} has unsupported language {lang}")
        linked[vector][lang].append(unit_id)
    return {
        vector: {lang: sorted(set(unit_ids)) for lang, unit_ids in sorted(languages.items())}
        for vector, languages in sorted(linked.items())
    }
