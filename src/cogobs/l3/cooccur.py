from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Any


def cooccurrence_edges(
    documents: list[dict[str, Any]],
    *,
    min_docs: int = 2,
    min_lift: float = 1.5,
    max_antag: float = 0.67,
) -> list[dict[str, float | int | str]]:
    if min_docs < 1 or min_lift < 0 or not 0 <= max_antag <= 1:
        raise ValueError("Invalid co-occurrence thresholds")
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
    for (left, right), shared_docs in sorted(pairs.items()):
        if shared_docs < min_docs:
            continue
        p_left, p_right = support[left] / count, support[right] / count
        p_pair = shared_docs / count
        expected = p_left * p_right
        lift = p_pair / expected if expected else 0.0
        antagonism = 1 - shared_docs / min(support[left], support[right])
        if lift >= min_lift and antagonism <= max_antag:
            edges.append(
                {
                    "source": left,
                    "target": right,
                    "docs": shared_docs,
                    "lift": round(lift, 4),
                    "antagonism": round(antagonism, 4),
                }
            )
    return edges
