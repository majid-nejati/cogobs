from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping

from cogobs.normalize import search

NEAR_BITS = 3


class Deduper:
    """Near-duplicate index over 64-bit simhashes."""

    def __init__(self, threshold: int = NEAR_BITS):
        self.threshold = threshold
        self._items: list[tuple[int, str]] = []

    def find(self, fingerprint: int) -> str | None:
        for other, unit_id in self._items:
            if (fingerprint ^ other).bit_count() <= self.threshold:
                return unit_id
        return None

    def add(self, fingerprint: int, unit_id: str) -> None:
        self._items.append((fingerprint, unit_id))


def deduplicate(documents: Iterable[Mapping[str, object]]) -> tuple[list[dict], dict[str, str]]:
    """Keep the first document for each normalized text and map duplicate IDs to it."""
    unique: list[dict] = []
    seen: dict[tuple[str, str], str] = {}
    duplicates: dict[str, str] = {}
    seen_ids: set[str] = set()
    for source in documents:
        document = dict(source)
        document_id = document.get("id")
        lang, text = document.get("lang"), document.get("text")
        if not isinstance(document_id, str) or not document_id:
            raise ValueError("Each document must have a non-empty string id")
        if document_id in seen_ids:
            raise ValueError(f"Duplicate input document ID: {document_id}")
        seen_ids.add(document_id)
        if lang not in {"fa", "ar", "en"} or not isinstance(text, str) or not text.strip():
            raise ValueError(f"Document {document_id} needs a supported language and non-empty text")
        normalized = search(lang, text)
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        key = (lang, digest)
        original = seen.get(key)
        if original is None:
            seen[key] = document_id
            unique.append(document)
        else:
            duplicates[document_id] = original
    return unique, duplicates
