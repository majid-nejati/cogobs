"""استخراج از صدا. نسخه: 1"""
from __future__ import annotations

from ..extract import claims
from . import asr, quality

VERSION = "1"


def process(path: str, lang: str) -> dict:
    quality_report = quality.check(path)
    if not quality_report["ok"]:
        return {
            "path": path,
            "quality": quality_report,
            "asr": None,
            "claims": [],
            "usable": False,
        }
    asr_report = asr.transcribe(path, lang)
    return {
        "path": path,
        "quality": quality_report,
        "asr": asr_report,
        "claims": claims(lang, asr_report["text"]) if asr_report["text"] else [],
        "usable": asr_report["usable"],
    }
