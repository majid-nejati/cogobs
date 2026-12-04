"""Build blinded annotation tasks stratified by family and language."""
from __future__ import annotations

import hashlib
import math
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

CALIB_PER_CELL = 2
MAIN_PER_CELL = 40
CALIB_ALPHA_MIN = 0.67
_SUPPORTED_LANGUAGES = {"fa", "ar", "en"}


@dataclass(frozen=True)
class Task:
    item_id: str
    lang: str
    family: str
    text: str
    round: Literal["calib", "main"]


def item_id(doc_id: str, family: str) -> str:
    if not isinstance(doc_id, str) or not doc_id:
        raise ValueError("doc_id must be a non-empty string")
    if not isinstance(family, str) or not family:
        raise ValueError("family must be a non-empty string")
    digest = hashlib.sha1(f"{doc_id}|{family}".encode()).hexdigest()[:10]
    return f"it_{digest}"


def meets_calibration_threshold(alpha: float | None) -> bool:
    if alpha is None:
        return False
    if (
        isinstance(alpha, bool)
        or not isinstance(alpha, (int, float))
        or not math.isfinite(alpha)
        or not 0 <= alpha <= 1
    ):
        raise ValueError("alpha must be None or a finite value between 0 and 1")
    return alpha >= CALIB_ALPHA_MIN


def build_tasks(
    docs: list[dict],
    families: list[str],
    langs: list[str],
    seed: int = 20260203,
) -> list[Task]:
    """Build per-(family, language) calibration and main annotation tasks."""
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    if not families or not langs:
        raise ValueError("families and langs must not be empty")
    if any(not isinstance(family, str) or not family for family in families):
        raise ValueError("families must contain non-empty strings")
    if len(set(families)) != len(families):
        raise ValueError("families must not contain duplicates")
    if any(
        not isinstance(lang, str) or lang not in _SUPPORTED_LANGUAGES
        for lang in langs
    ):
        raise ValueError("langs may contain only fa, ar, and en")
    if len(set(langs)) != len(langs):
        raise ValueError("langs must not contain duplicates")

    requested_families = set(families)
    requested_langs = set(langs)
    pool: dict[tuple[str, str], dict[str, dict]] = {}
    seen_ids: set[str] = set()
    for row_number, document in enumerate(docs, start=1):
        if not isinstance(document, Mapping):
            raise TypeError(f"Document {row_number} must be a mapping")
        document_id = document.get("id")
        lang = document.get("lang")
        text = document.get("body")
        vectors = document.get("vectors")
        if not isinstance(document_id, str) or not document_id:
            raise ValueError(f"Document {row_number} needs a non-empty id")
        if document_id in seen_ids:
            raise ValueError(f"Duplicate document id: {document_id}")
        seen_ids.add(document_id)
        if not isinstance(lang, str) or lang not in _SUPPORTED_LANGUAGES:
            raise ValueError(f"Document {document_id} has an unsupported language")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Document {document_id} needs a non-empty body")
        if not isinstance(vectors, (list, tuple, set)):
            raise TypeError(f"Document {document_id} vectors must be a collection")
        if any(not isinstance(vector, str) or not vector for vector in vectors):
            raise ValueError(f"Document {document_id} has an invalid vector ID")
        if lang not in requested_langs:
            continue
        document_families = {vector.split(".", 1)[0] for vector in vectors}
        for family in sorted(document_families & requested_families):
            pool.setdefault((family, lang), {})[document_id] = dict(document)

    rng = random.Random(seed)
    tasks: list[Task] = []
    for (family, lang), documents_by_id in sorted(pool.items()):
        documents = list(documents_by_id.values())
        rng.shuffle(documents)
        limit = min(len(documents), CALIB_PER_CELL + MAIN_PER_CELL)
        for index, document in enumerate(documents[:limit]):
            tasks.append(
                Task(
                    item_id(document["id"], family),
                    lang,
                    family,
                    document["body"],
                    "calib" if index < CALIB_PER_CELL else "main",
                )
            )
    rng.shuffle(tasks)
    return tasks


def build_map(
    tasks: Sequence[Task], docs: Sequence[Mapping[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Map each opaque item ID to its source document and family labels."""
    tasks_by_id: dict[str, Task] = {}
    for task in tasks:
        if task.item_id in tasks_by_id:
            raise ValueError(f"Duplicate task item ID: {task.item_id}")
        tasks_by_id[task.item_id] = task

    documents_by_id: dict[str, Mapping[str, Any]] = {}
    for row_number, document in enumerate(docs, start=1):
        if not isinstance(document, Mapping):
            raise TypeError(f"Document {row_number} must be a mapping")
        document_id = document.get("id")
        if not isinstance(document_id, str) or not document_id:
            raise ValueError(f"Document {row_number} needs a non-empty id")
        if document_id in documents_by_id:
            raise ValueError(f"Duplicate document id: {document_id}")
        vectors = document.get("vectors")
        if not isinstance(vectors, (list, tuple, set)):
            raise TypeError(f"Document {document_id} vectors must be a collection")
        if any(not isinstance(vector, str) or not vector for vector in vectors):
            raise ValueError(f"Document {document_id} has an invalid vector ID")
        documents_by_id[document_id] = document

    result: dict[str, dict[str, Any]] = {}
    for document_id, document in documents_by_id.items():
        lang = document.get("lang")
        vectors = document["vectors"]
        families = {vector.split(".", 1)[0] for vector in vectors}
        for family in families:
            candidate_id = item_id(document_id, family)
            task = tasks_by_id.get(candidate_id)
            if task is None:
                continue
            if task.family != family or task.lang != lang:
                raise ValueError(f"Item ID collision or metadata mismatch: {candidate_id}")
            if candidate_id in result:
                raise ValueError(f"Duplicate source mapping for item {candidate_id}")
            result[candidate_id] = {
                "doc_id": document_id,
                "family": family,
                "vectors": sorted(
                    vector for vector in vectors if vector.split(".", 1)[0] == family
                ),
            }

    missing = tasks_by_id.keys() - result.keys()
    if missing:
        raise ValueError(f"Could not map source documents for items: {sorted(missing)}")
    return result


def coverage(tasks: Sequence[Task]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for task in tasks:
        key = f"{task.family}|{task.lang}"
        counts[key] = counts.get(key, 0) + 1
    return counts
