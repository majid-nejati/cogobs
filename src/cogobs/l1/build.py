"""ساخت واحدهای L1 از متن و رسانهٔ تصویری."""
from __future__ import annotations

from .extract import claims
from .image.extract import process as image_process
from .image.templates import Library
from .simhash import simhash


def _document_text(document: dict) -> str:
    body = document.get("body", document.get("text", ""))
    if not isinstance(body, str):
        raise TypeError(f"Document {document.get('id')!r} body/text must be a string")
    return body


def _append_claim(
    *,
    units: list[dict],
    seen: dict[int, str],
    duplicates: dict[str, str],
    document: dict,
    claim: dict,
    media: str | None,
) -> None:
    document_id = document["id"]
    lang = document["lang"]
    text = claim["text"]
    fingerprint = simhash(lang, text)
    unit_id = (
        f"{document_id}:m{len(units)}"
        if media
        else f"{document_id}:t{claim.get('index', len(units))}"
    )
    prior = seen.get(fingerprint)
    if prior is not None:
        duplicates[unit_id] = prior
        return
    seen[fingerprint] = unit_id
    units.append(
        {
            "id": unit_id,
            "doc_id": document_id,
            "lang": lang,
            "text": text,
            "simhash": fingerprint,
            "media": media,
        }
    )


def build(
    documents: list[dict],
    media: dict | None = None,
    lib: Library | None = None,
) -> dict:
    media = media or {}
    lib = lib or Library()
    units: list[dict] = []
    seen: dict[int, str] = {}
    duplicates: dict[str, str] = {}
    media_reports: list[dict] = []

    for document in sorted(documents, key=lambda row: row["id"]):
        document_id = document["id"]
        lang = document["lang"]
        if lang not in {"fa", "ar", "en"}:
            raise ValueError(f"Unsupported language on document {document_id}: {lang!r}")

        for claim in claims(lang, _document_text(document)):
            _append_claim(
                units=units,
                seen=seen,
                duplicates=duplicates,
                document=document,
                claim=claim,
                media=None,
            )

        for path in media.get(document_id, []):
            report = image_process(path, lang, lib)
            media_reports.append(report)
            if not report.get("usable"):
                continue
            for claim in report["claims"]:
                _append_claim(
                    units=units,
                    seen=seen,
                    duplicates=duplicates,
                    document=document,
                    claim=claim,
                    media=path,
                )

    return {
        "units": units,
        "duplicates": duplicates,
        "media_reports": media_reports,
    }
