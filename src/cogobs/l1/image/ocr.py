"""OCR دو-موتوره با تطبیق متقاطع. اختلاف بالا → صف بازبینی."""
from __future__ import annotations

import shutil
from difflib import SequenceMatcher

from PIL import Image

LANGS = {"fa": "fas", "ar": "ara", "en": "eng"}
MODES = (3, 6)
MAX_DISAGREE = 0.15


def available() -> bool:
    if shutil.which("tesseract") is None:
        return False
    try:
        import pytesseract  # noqa: F401
    except ImportError:
        return False
    return True


def _run(img: Image.Image, lang: str, psm: int) -> str:
    import pytesseract

    try:
        return pytesseract.image_to_string(
            img,
            lang=LANGS[lang],
            config=f"--psm {psm}",
        ).strip()
    except Exception:  # noqa: BLE001
        return ""


def extract(img: Image.Image, lang: str) -> dict:
    if lang not in LANGS:
        raise ValueError(f"Unknown OCR language: {lang!r}")
    if not available():
        return {
            "text": "",
            "disagreement": None,
            "needs_review": True,
            "engines": 0,
            "reason": "موتور OCR نصب نیست",
        }
    outs = [_run(img, lang, mode) for mode in MODES]
    best = max(outs, key=len)
    if not best:
        return {
            "text": "",
            "disagreement": None,
            "needs_review": True,
            "engines": 2,
            "reason": "متنی استخراج نشد",
        }
    disagreement = round(
        1 - SequenceMatcher(None, outs[0], outs[1]).ratio(),
        3,
    )
    return {
        "text": best,
        "disagreement": disagreement,
        "needs_review": disagreement > MAX_DISAGREE,
        "engines": 2,
        "reason": "",
    }
