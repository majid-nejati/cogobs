from __future__ import annotations

import re
from collections.abc import Mapping

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?؟۔])\s+|\n+")
_FORMULAIC = re.compile(
    r"(همه می‌گویند|همیشه|قربانی|اجماع|بدون تردید|"
    r"everyone knows|always|victim|without doubt)",
    re.IGNORECASE,
)


def formulaic(text: str) -> bool:
    return bool(_FORMULAIC.search(text)) or len(text.split()) <= 3


def claims(lang: str, text: str) -> list[dict]:
    """Split OCR/plain text into reviewable claim sentences."""
    if lang not in {"fa", "ar", "en"}:
        raise ValueError(f"Unsupported language: {lang!r}")
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    sentences = [
        sentence.strip()
        for sentence in _SENTENCE_BOUNDARY.split(text)
        if sentence.strip()
    ]
    return [
        {
            "lang": lang,
            "text": sentence,
            "index": index,
            "formulaic": formulaic(sentence),
        }
        for index, sentence in enumerate(sentences)
    ]


def extract_units(document: Mapping[str, object]) -> list[dict[str, str]]:
    document_id, lang, text = document.get("id"), document.get("lang"), document.get("text")
    if not isinstance(document_id, str) or lang not in {"fa", "ar", "en"}:
        raise ValueError("Document must have an id and a supported language")
    if not isinstance(text, str):
        raise TypeError(f"Document {document_id} text must be a string")
    sentences = [sentence.strip() for sentence in _SENTENCE_BOUNDARY.split(text) if sentence.strip()]
    units = [
        {"id": f"{document_id}:{index}", "doc_id": document_id, "lang": lang, "text": sentence}
        for index, sentence in enumerate(sentences)
    ]
    if "timestamp" in document:
        for unit in units:
            unit["timestamp"] = str(document["timestamp"])
    return units
