import math
import struct
import wave
from pathlib import Path

from cogobs.l1.audio import asr, extract, quality


def _write_wav(path: Path, *, seconds: float, amplitude: int = 4000, rate: int = 16000):
    frames = int(seconds * rate)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        payload = bytearray()
        for index in range(frames):
            sample = int(amplitude * math.sin(2 * math.pi * 440 * index / rate))
            payload.extend(struct.pack("<h", sample))
        handle.writeframes(payload)


def test_asr_unavailable(monkeypatch):
    monkeypatch.setattr(asr, "available", lambda: False)
    result = asr.transcribe("x.wav", "fa")
    assert result["usable"] is False
    assert "ASR" in result["reason"]


def test_quality_rejects_short(tmp_path):
    path = tmp_path / "short.wav"
    _write_wav(path, seconds=1.0)
    result = quality.check(str(path))
    assert result["ok"] is False
    assert any("کوتاه" in reason for reason in result["reasons"])


def test_quality_accepts_loud_enough(tmp_path):
    path = tmp_path / "ok.wav"
    _write_wav(path, seconds=4.0, amplitude=5000)
    result = quality.check(str(path))
    assert result["ok"] is True
    assert result["duration"] == 4.0


def test_extract_skips_asr_on_bad_quality(tmp_path, monkeypatch):
    path = tmp_path / "bad.wav"
    _write_wav(path, seconds=1.0)
    monkeypatch.setattr(asr, "transcribe", lambda *args, **kwargs: None)
    result = extract.process(str(path), "en")
    assert result["usable"] is False
    assert result["asr"] is None


def test_extract_builds_claims_when_asr_usable(tmp_path, monkeypatch):
    path = tmp_path / "ok.wav"
    _write_wav(path, seconds=4.0, amplitude=5000)
    monkeypatch.setattr(asr, "available", lambda: True)
    monkeypatch.setattr(
        asr,
        "transcribe",
        lambda p, lang: {
            "text": "Hello audio. Second claim.",
            "reason": "",
            "usable": True,
        },
    )
    result = extract.process(str(path), "en")
    assert result["usable"] is True
    assert len(result["claims"]) == 2
