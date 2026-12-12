"""رونویسی صدا. faster-whisper اگر نصب باشد."""
from __future__ import annotations

LANGS = {"fa": "fa", "ar": "ar", "en": "en"}
_model = None


def available() -> bool:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False
    return True


def transcribe(path: str, lang: str) -> dict:
    global _model
    if lang not in LANGS:
        raise ValueError(f"Unknown ASR language: {lang!r}")
    if not available():
        return {
            "text": "",
            "reason": "موتور ASR نصب نیست",
            "usable": False,
        }
    if _model is None:
        from faster_whisper import WhisperModel

        _model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _info = _model.transcribe(
        path, language=LANGS[lang], beam_size=1
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return {
        "text": text,
        "reason": "" if text else "رونویسی خالی",
        "usable": bool(text),
    }
