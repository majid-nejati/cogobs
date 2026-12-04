from __future__ import annotations

import random
from collections import Counter
from itertools import combinations
from math import isfinite
from typing import Any


def _bootstrap_lift(
    documents: list[set[str]],
    left: str,
    right: str,
    iterations: int,
    seed: int,
) -> tuple[float, float, int]:
    generator = random.Random(seed)
    sample_size = len(documents)
    lifts = []
    for _ in range(iterations):
        sample = [
            documents[generator.randrange(sample_size)]
            for _ in range(sample_size)
        ]
        left_count = sum(left in vectors for vectors in sample)
        right_count = sum(right in vectors for vectors in sample)
        if not left_count or not right_count:
            continue
        joint_count = sum(left in vectors and right in vectors for vectors in sample)
        lifts.append(joint_count * sample_size / (left_count * right_count))
    if not lifts:
        return 0.0, 0.0, 0
    lifts.sort()
    low = lifts[int(0.025 * (len(lifts) - 1))]
    high = lifts[int(0.975 * (len(lifts) - 1))]
    return round(low, 4), round(high, 4), len(lifts)


def cooccurrence_edges(
    documents: list[dict[str, Any]],
    *,
    min_docs: int = 2,
    min_lift: float = 1.5,
    max_antag: float = 0.67,
    boot: int = 0,
    min_boot_valid: int = 20,
    seed: int = 13,
) -> list[dict[str, float | int | str]]:
    if (
        type(min_docs) is not int
        or min_docs < 1
        or isinstance(min_lift, bool)
        or not isinstance(min_lift, (int, float))
        or not isfinite(min_lift)
        or min_lift < 0
        or isinstance(max_antag, bool)
        or not isinstance(max_antag, (int, float))
        or not isfinite(max_antag)
        or not 0 <= max_antag <= 1
    ):
        raise ValueError("Invalid co-occurrence thresholds")
    if type(boot) is not int or boot < 0:
        raise ValueError("boot must be a non-negative integer")
    if type(min_boot_valid) is not int or min_boot_valid < 1:
        raise ValueError("min_boot_valid must be a positive integer")
    if boot and min_boot_valid > boot:
        raise ValueError("min_boot_valid cannot exceed boot")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    unit_vectors: list[set[str]] = []
    seen_document_ids: set[str] = set()
    for index, document in enumerate(documents):
        document_id = document.get("id")
        if document_id is None:
            document_id = str(index)
        if not isinstance(document_id, str) or not document_id:
            raise ValueError("Each document needs a non-empty string id")
        if document_id in seen_document_ids:
            raise ValueError(f"Duplicate document ID in co-occurrence input: {document_id}")
        seen_document_ids.add(document_id)
        vectors = document.get("vectors", [])
        if not isinstance(vectors, (list, tuple, set)):
            raise TypeError("document.vectors must be a collection of vector IDs")
        if any(not isinstance(vector, str) or not vector for vector in vectors):
            raise ValueError("document.vectors may contain only non-empty string IDs")
        unit_vectors.append(set(vectors))
    count = len(unit_vectors)
    if count == 0:
        return []

    support: Counter[str] = Counter(vector for vectors in unit_vectors for vector in vectors)
    pairs: Counter[tuple[str, str]] = Counter(
        pair for vectors in unit_vectors for pair in combinations(sorted(vectors), 2)
    )
    edges = []
    for pair_index, ((left, right), shared_docs) in enumerate(sorted(pairs.items())):
        if shared_docs < min_docs:
            continue
        p_left, p_right = support[left] / count, support[right] / count
        p_pair = shared_docs / count
        expected = p_left * p_right
        lift = p_pair / expected if expected else 0.0
        antagonism = 1 - shared_docs / min(support[left], support[right])
        if lift >= min_lift and antagonism <= max_antag:
            edge: dict[str, float | int | str] = {
                "source": left,
                "target": right,
                "docs": shared_docs,
                "lift": round(lift, 4),
                "antagonism": round(antagonism, 4),
            }
            if boot:
                ci_low, ci_high, valid = _bootstrap_lift(
                    unit_vectors, left, right, boot, seed + pair_index
                )
                if valid < min_boot_valid:
                    continue
                edge.update(
                    {
                        "ci_low": ci_low,
                        "ci_high": ci_high,
                        "boot_valid": valid,
                    }
                )
            edges.append(edge)
    return edges
