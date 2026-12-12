import wave

from cogobs.l1.audio import asr
from cogobs.l1.build import build

DOC = {
    "id": "d1",
    "lang": "fa",
    "published_at": "2026-01-01T00:00:00Z",
    "body": "جلسه ساعت 10 برگزار شد و صورت‌جلسه منتشر می‌شود.",
}


def wav(path, seconds=5, rate=8000, amp=4000):
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(
            b"".join(
                int(amp).to_bytes(2, "little", signed=True)
                for _ in range(int(rate * seconds))
            )
        )


def test_audio_asset_recorded(tmp_path, monkeypatch):
    monkeypatch.setattr(asr, "available", lambda: False)
    path = tmp_path / "a.wav"
    wav(path)
    result = build([DOC], {DOC["id"]: [{"path": str(path), "kind": "audio"}]})
    assert result["assets"][0]["kind"] == "audio"


def test_audio_claims_tagged(tmp_path, monkeypatch):
    monkeypatch.setattr(asr, "available", lambda: True)
    monkeypatch.setattr(
        asr,
        "transcribe",
        lambda path, lang: {
            "text": "ما همیشه قربانی بودیم و کسی نشنید",
            "usable": True,
            "reason": "",
        },
    )
    path = tmp_path / "b.wav"
    wav(path)
    result = build([DOC], {DOC["id"]: [{"path": str(path), "kind": "audio"}]})
    assert any(instance["source"] == "audio" for instance in result["instances"])


def test_bad_audio_no_units(tmp_path, monkeypatch):
    monkeypatch.setattr(asr, "available", lambda: False)
    path = tmp_path / "c.wav"
    wav(path, 1)
    result = build([DOC], {DOC["id"]: [{"path": str(path), "kind": "audio"}]})
    assert result["assets"][0]["usable"] is False
