"""Coder agreement with item consensus and exclusion summaries."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from collections.abc import Set as AbstractSet

MIN_ITEMS = 10
EXCLUDE_BELOW = 0.50


def _validate_sheets(
    sheets: Mapping[str, Mapping[str, AbstractSet[str]]],
) -> None:
    if not isinstance(sheets, Mapping):
        raise TypeError("sheets must be a mapping of coders to item labels")
    for coder, rows in sheets.items():
        if not isinstance(coder, str) or not coder:
            raise ValueError("Coder IDs must be non-empty strings")
        if not isinstance(rows, Mapping):
            raise TypeError(f"Sheets for coder {coder} must be a mapping")
        for item, vectors in rows.items():
            if not isinstance(item, str) or not item:
                raise ValueError(f"Coder {coder} has an invalid item ID")
            if not isinstance(vectors, (set, frozenset)):
                raise TypeError(f"Coder {coder}, item {item} vectors must be a set")
            if any(not isinstance(vector, str) or not vector for vector in vectors):
                raise ValueError(
                    f"Coder {coder}, item {item} vectors must be non-empty strings"
                )


def _jacc(a: AbstractSet[str], b: AbstractSet[str]) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def consensus(
    sheets: Mapping[str, Mapping[str, AbstractSet[str]]],
) -> dict[str, set[str]]:
    _validate_sheets(sheets)
    by_item: dict[str, list[frozenset[str]]] = {}
    for rows in sheets.values():
        for item, vectors in rows.items():
            by_item.setdefault(item, []).append(frozenset(vectors))

    result: dict[str, set[str]] = {}
    for item, labels in by_item.items():
        counts = Counter(labels)
        winner, _ = min(
            counts.items(),
            key=lambda entry: (-entry[1], tuple(sorted(entry[0]))),
        )
        result[item] = set(winner)
    return result


def per_coder(
    sheets: Mapping[str, Mapping[str, AbstractSet[str]]],
) -> dict[str, dict[str, float | int | bool | str]]:
    cons = consensus(sheets)
    out: dict[str, dict[str, float | int | bool | str]] = {}
    for coder, rows in sheets.items():
        scores = [_jacc(vectors, cons[item]) for item, vectors in rows.items()]
        n_items = len(scores)
        agreement = sum(scores) / n_items if n_items else 0.0
        excluded = n_items < MIN_ITEMS or agreement < EXCLUDE_BELOW
        reason = (
            "کم‌نمونه"
            if n_items < MIN_ITEMS
            else "انحراف"
            if agreement < EXCLUDE_BELOW
            else ""
        )
        out[coder] = {
            "n_items": n_items,
            "agreement": round(agreement, 3),
            "excluded": excluded,
            "reason": reason,
        }
    return out


def active(
    sheets: Mapping[str, Mapping[str, AbstractSet[str]]],
    stats: Mapping[str, Mapping[str, object]],
) -> dict[str, Mapping[str, AbstractSet[str]]]:
    return {
        coder: rows
        for coder, rows in sheets.items()
        if not stats[coder]["excluded"]
    }
