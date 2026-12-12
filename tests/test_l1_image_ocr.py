from PIL import Image

from cogobs.l1.image import ocr


def test_unavailable_engine_needs_review(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: False)
    result = ocr.extract(Image.new("RGB", (64, 64), color=0), "fa")
    assert result["needs_review"] is True
    assert result["engines"] == 0
    assert "OCR" in result["reason"]


def test_empty_extraction_needs_review(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(ocr, "_run", lambda img, lang, psm: "")
    result = ocr.extract(Image.new("RGB", (64, 64), color=0), "en")
    assert result["text"] == ""
    assert result["needs_review"] is True
    assert result["engines"] == 2


def test_disagreement_triggers_review(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: True)

    def fake_run(img, lang, psm):
        return "hello world" if psm == 3 else "HELLO WORLD!!!"

    monkeypatch.setattr(ocr, "_run", fake_run)
    result = ocr.extract(Image.new("RGB", (64, 64), color=0), "en")
    assert result["text"]
    assert result["disagreement"] is not None
    assert result["needs_review"] is (result["disagreement"] > ocr.MAX_DISAGREE)


def test_agreement_keeps_best_text(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(
        ocr,
        "_run",
        lambda img, lang, psm: "same text",
    )
    result = ocr.extract(Image.new("RGB", (64, 64), color=0), "en")
    assert result["text"] == "same text"
    assert result["disagreement"] == 0.0
    assert result["needs_review"] is False
