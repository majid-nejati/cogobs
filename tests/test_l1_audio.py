import wave

from cogobs.l1.audio import asr, extract, quality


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


def test_short_rejected(tmp_path):
    path = tmp_path / "a.wav"
    wav(path, 1)
    assert quality.check(str(path))["ok"] is False


def test_silent_rejected(tmp_path):
    path = tmp_path / "b.wav"
    wav(path, 5, amp=10)
    assert any("بی‌صدا" in reason for reason in quality.check(str(path))["reasons"])


def test_good_accepted(tmp_path):
    path = tmp_path / "c.wav"
    wav(path, 5)
    assert quality.check(str(path))["ok"] is True


def test_missing_file(tmp_path):
    assert quality.check(str(tmp_path / "x.wav"))["ok"] is False


def test_no_asr_unusable(tmp_path, monkeypatch):
    monkeypatch.setattr(asr, "available", lambda: False)
    path = tmp_path / "d.wav"
    wav(path, 5)
    assert extract.process(str(path), "fa")["usable"] is False


def test_transcript_becomes_claims(tmp_path, monkeypatch):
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
    path = tmp_path / "e.wav"
    wav(path, 5)
    assert extract.process(str(path), "fa")["claims"]
