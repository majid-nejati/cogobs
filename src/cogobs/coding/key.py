"""Write and score the calibration answer key."""
from __future__ import annotations

import csv
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from pathlib import Path

from cogobs.eval.metrics import nominal_alpha

from .pack import CALIB_ALPHA_MIN, Task


def _validate_vectors(vectors: AbstractSet[str], source: str) -> set[str]:
    if not isinstance(vectors, (set, frozenset)):
        raise TypeError(f"{source} vectors must be a set")
    if any(not isinstance(vector, str) or not vector for vector in vectors):
        raise ValueError(f"{source} vectors must contain non-empty strings")
    return set(vectors)


def _mapped_vectors(value: object, item_id: str, family: str) -> list[str]:
    if not isinstance(value, list):
        raise TypeError(f"Pack mapping for {item_id} must contain a vector list")
    if any(not isinstance(vector, str) or not vector for vector in value):
        raise ValueError(f"Pack mapping for {item_id} has invalid vectors")
    if len(value) != len(set(value)):
        raise ValueError(f"Pack mapping for {item_id} has duplicate vectors")
    outside_family = [
        vector for vector in value if vector.split(".", 1)[0] != family
    ]
    if outside_family:
        raise ValueError(
            f"Pack mapping for {item_id} contains vectors outside family {family}"
        )
    return sorted(value)


def write_key(
    tasks: Sequence[Task],
    pack_map: Mapping[str, Mapping[str, object]],
    path: str | Path,
) -> int:
    """Write calibration labels from the private item-to-source pack map."""
    if not isinstance(pack_map, Mapping):
        raise TypeError("pack_map must be a mapping")
    rows: list[list[str]] = []
    seen_items: set[str] = set()
    for task in tasks:
        if task.round != "calib":
            continue
        if task.item_id in seen_items:
            raise ValueError(f"Duplicate calibration item ID: {task.item_id}")
        seen_items.add(task.item_id)
        mapping = pack_map.get(task.item_id)
        if mapping is None:
            raise ValueError(f"No pack mapping for calibration item {task.item_id}")
        if not isinstance(mapping, Mapping):
            raise TypeError(f"Pack mapping for {task.item_id} must be a mapping")
        if mapping.get("family") != task.family:
            raise ValueError(f"Pack mapping family mismatch for {task.item_id}")
        if not isinstance(mapping.get("doc_id"), str) or not mapping["doc_id"]:
            raise ValueError(f"Pack mapping has no source document for {task.item_id}")
        vectors = _mapped_vectors(
            mapping.get("vectors"), task.item_id, task.family
        )
        if not vectors:
            raise ValueError(f"Calibration item has no mapped vectors: {task.item_id}")
        rows.append([task.item_id, task.lang, task.family, ";".join(vectors)])

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", newline="", encoding="utf-8-sig") as output:
        writer = csv.writer(output)
        writer.writerow(["item_id", "lang", "family", "vectors"])
        writer.writerows(rows)
    return len(rows)


def score(
    returns: Mapping[str, Mapping[str, AbstractSet[str]]],
    key: Mapping[str, AbstractSet[str]],
) -> dict[str, dict[str, float | int | bool | None]]:
    """Score each coder against gold labels using nominal Krippendorff alpha."""
    gold_labels = {
        item: frozenset(_validate_vectors(vectors, f"Key item {item}"))
        for item, vectors in key.items()
    }
    out: dict[str, dict[str, float | int | bool | None]] = {}
    for coder, coder_returns in returns.items():
        if not isinstance(coder, str) or not coder:
            raise ValueError("Coder IDs must be non-empty strings")
        if not isinstance(coder_returns, Mapping):
            raise TypeError(f"Returns for coder {coder} must be a mapping")
        units: list[list[frozenset[str]]] = []
        for item in sorted(gold_labels):
            if item not in coder_returns:
                continue
            labels = _validate_vectors(coder_returns[item], f"Coder {coder}, item {item}")
            units.append([gold_labels[item], frozenset(labels)])
        value = nominal_alpha(units)
        if (
            value is None
            and len(units) >= 2
            and all(gold == returned for gold, returned in units)
        ):
            value = 1.0
        out[coder] = {
            "alpha": None if value is None else round(value, 3),
            "n": len(units),
            "passed": value is not None and value >= CALIB_ALPHA_MIN,
        }
    return out
