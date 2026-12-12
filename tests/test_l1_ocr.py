from PIL import Image

from cogobs.l1.image import ocr


def test_unavailable_is_review(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: False)
    result = ocr.extract(Image.new("RGB", (100, 50)), "fa")
    assert result["needs_review"] is True and result["engines"] == 0


def test_identical_engines_no_review(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(ocr, "_run", lambda image, lang, psm: "همه می‌گویند")
    result = ocr.extract(Image.new("RGB", (100, 50)), "fa")
    assert result["needs_review"] is False and result["disagreement"] == 0.0


def test_divergent_engines_review(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(
        ocr,
        "_run",
        lambda image, lang, psm: (
            "همه می‌گویند" if psm == 3 else "قیمت بالا رفت"
        ),
    )
    assert ocr.extract(Image.new("RGB", (100, 50)), "fa")["needs_review"] is True
