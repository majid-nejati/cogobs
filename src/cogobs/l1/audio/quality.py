"""دروازهٔ کیفیت صدا: مدت و بلندی."""
from __future__ import annotations

import wave

MIN_SEC = 3.0
MAX_SEC = 300.0
MIN_RMS = 200.0


def check(path: str) -> dict:
    reasons: list[str] = []
    try:
        with wave.open(path, "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            duration = frames / max(1, rate)
            raw = handle.readframes(min(frames, rate * 5))
    except (wave.Error, FileNotFoundError, OSError):
        return {
            "ok": False,
            "reasons": ["فرمت پشتیبانی نمی‌شود"],
            "duration": None,
        }
    if duration < MIN_SEC:
        reasons.append(f"کوتاه: {duration:.1f}s")
    if duration > MAX_SEC:
        reasons.append(f"بلند: {duration:.0f}s")
    if raw:
        samples = memoryview(raw).cast("h")
        if len(samples) == 0:
            reasons.append("بی‌صدا")
        else:
            rms = (sum(sample * sample for sample in samples) / len(samples)) ** 0.5
            if rms < MIN_RMS:
                reasons.append("بی‌صدا")
    return {
        "ok": not reasons,
        "reasons": reasons,
        "duration": round(duration, 1),
    }
