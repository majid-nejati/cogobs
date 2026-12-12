"""ساخت واحد/گونه/نمونه از متن و تصویر. نسخه: 2"""
from __future__ import annotations

import hashlib

from .audio.extract import process as audio_process
from .dedupe import Deduper
from .extract import claims
from .image.extract import process as image_process
from .image.templates import Library
from .media import entries as media_entries
from .simhash import simhash

VERSION = "2"


def _uid(text: str) -> str:
    return "u_" + hashlib.sha1(text.encode()).hexdigest()[:12]


def _document_text(document: dict) -> str:
    body = document.get("body", document.get("text", ""))
    if not isinstance(body, str):
        raise TypeError(f"Document {document.get('id')!r} body/text must be a string")
    return body


def _published_at(document: dict) -> str:
    value = document.get("published_at", document.get("timestamp", ""))
    return str(value)


def build(
    documents: list[dict],
    media: dict | None = None,
    lib: Library | None = None,
) -> dict:
    deduper = Deduper()
    media_map = media_entries(media or {})
    lib = lib or Library()
    units: dict[str, dict] = {}
    instances: list[dict] = []
    images: list[dict] = []
    audio: list[dict] = []

    def add(text: str, document: dict, source: str) -> None:
        fingerprint = simhash(document["lang"], text)
        unit_id = deduper.find(fingerprint)
        if unit_id is None:
            unit_id = _uid(text)
            deduper.add(fingerprint, unit_id)
            units[unit_id] = {
                "unit_id": unit_id,
                "canonical": text,
                "lang": document["lang"],
                "formulaic": any(
                    claim["formulaic"] for claim in claims(document["lang"], text)
                ),
                "first_seen": _published_at(document),
                "n": 0,
                "source": source,
            }
        units[unit_id]["n"] += 1
        instances.append(
            {
                "unit_id": unit_id,
                "document_id": document["id"],
                "lang": document["lang"],
                "seen_at": _published_at(document),
                "source": source,
            }
        )

    for document in sorted(
        documents, key=lambda row: (_published_at(row), row["id"])
    ):
        lang = document["lang"]
        if lang not in {"fa", "ar", "en"}:
            raise ValueError(
                f"Unsupported language on document {document['id']}: {lang!r}"
            )
        for claim in claims(lang, _document_text(document)):
            add(claim["text"], document, "text")
        for item in media_map.get(document["id"], []):
            path = item["path"]
            kind = item["kind"]
            if kind == "image":
                report = image_process(path, lang, lib)
                images.append(
                    {
                        "document_id": document["id"],
                        "path": path,
                        "kind": kind,
                        "usable": report["usable"],
                        "quality": report["quality"],
                        "ocr": report["ocr"],
                        "template": report["template"],
                    }
                )
                if report["usable"]:
                    for claim in report["claims"]:
                        add(claim["text"], document, "image")
            elif kind == "audio":
                report = audio_process(path, lang)
                audio.append(
                    {
                        "document_id": document["id"],
                        "path": path,
                        "kind": kind,
                        "usable": report["usable"],
                        "quality": report["quality"],
                        "asr": report["asr"],
                    }
                )
                if report["usable"]:
                    for claim in report["claims"]:
                        add(claim["text"], document, "audio")

    return {
        "units": list(units.values()),
        "instances": instances,
        "images": images,
        "audio": audio,
    }
