"""استخراج از تصویر: کیفیت → pHash → OCR → ادعا. نسخه: 1"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from ..extract import claims
from . import ocr, quality
from .phash import dhash
from .templates import Library

VERSION = "1"


def process(path: str, lang: str, lib: Library) -> dict:
    with Image.open(Path(path)) as img:
        img.load()
        quality_report = quality.check(img)
        fingerprint = dhash(img)
        template = lib.match(fingerprint)
        if not quality_report["ok"]:
            return {
                "path": path,
                "quality": quality_report,
                "phash": fingerprint,
                "template": template,
                "ocr": None,
                "claims": [],
                "usable": False,
            }
        ocr_report = ocr.extract(img, lang)
    return {
        "path": path,
        "quality": quality_report,
        "phash": fingerprint,
        "template": template,
        "ocr": ocr_report,
        "claims": claims(lang, ocr_report["text"]) if ocr_report["text"] else [],
        "usable": bool(ocr_report["text"]) and not ocr_report["needs_review"],
    }
