from PIL import Image, ImageDraw

from cogobs.l1.image import extract as image_extract
from cogobs.l1.image.templates import Library


def _busy(path, size=(320, 320)):
    image = Image.new("RGB", size, color=(240, 240, 240))
    draw = ImageDraw.Draw(image)
    for index in range(0, size[0], 16):
        draw.line((index, 0, index, size[1]), fill=(20, 20, 20), width=2)
        draw.line((0, index, size[0], index), fill=(20, 20, 20), width=2)
    image.save(path)


def test_rejects_low_quality_without_ocr(tmp_path, monkeypatch):
    path = tmp_path / "small.png"
    Image.new("RGB", (40, 40), color=0).save(path)
    monkeypatch.setattr(image_extract.ocr, "extract", lambda *args, **kwargs: None)
    result = image_extract.process(str(path), "en", Library())
    assert result["usable"] is False
    assert result["ocr"] is None
    assert result["claims"] == []
    assert result["quality"]["ok"] is False


def test_builds_claims_when_ocr_agrees(tmp_path, monkeypatch):
    path = tmp_path / "ok.png"
    _busy(path)
    monkeypatch.setattr(image_extract.ocr, "available", lambda: True)
    monkeypatch.setattr(
        image_extract.ocr,
        "_run",
        lambda img, lang, psm: "Hello world. Second claim.",
    )
    result = image_extract.process(str(path), "en", Library())
    assert result["usable"] is True
    assert result["ocr"]["needs_review"] is False
    assert len(result["claims"]) == 2
    assert result["claims"][0]["text"] == "Hello world."
