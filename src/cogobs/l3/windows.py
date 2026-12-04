from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any


def group_windows(
    documents: list[dict[str, Any]], window_hours: float = 6
) -> list[list[dict[str, Any]]]:
    if window_hours <= 0:
        raise ValueError("window_hours must be positive")
    parsed = []
    for document in documents:
        timestamp = document.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
        if not isinstance(timestamp, datetime):
            raise TypeError(f"Document {document.get('id')} needs a timestamp")
        if timestamp.utcoffset() is None:
            raise ValueError(f"Document {document.get('id')} timestamp needs a timezone")
        parsed.append((timestamp, document))
    parsed.sort(key=lambda item: (item[0], str(item[1].get("id", ""))))

    width = timedelta(hours=window_hours)
    windows: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    start: datetime | None = None
    for timestamp, document in parsed:
        if start is None or timestamp - start < width:
            if start is None:
                start = timestamp
            current.append(document)
        else:
            windows.append(current)
            current = [document]
            start = timestamp
    if current:
        windows.append(current)
    return windows


def vector_sets_by_document(codings: list[dict[str, Any]]) -> dict[str, set[str]]:
    result: dict[str, set[str]] = defaultdict(set)
    for coding in codings:
        doc_id, vector = coding.get("doc_id"), coding.get("vector")
        if isinstance(doc_id, str) and isinstance(vector, str):
            result[doc_id].add(vector)
    return dict(result)
