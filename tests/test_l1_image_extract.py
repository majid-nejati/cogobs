from PIL import Image, ImageDraw

from cogobs.l1.image import extract, ocr
from cogobs.l1.image.templates import Library


def textured(path):
    image = Image.new("RGB", (400, 300), "black")
    draw = ImageDraw.Draw(image)
    for index in range(0, 400, 10):
        draw.line([(index, 0), (index, 300)], fill="white")
    image.save(path)


def test_quality_fail_skips_ocr(tmp_path):
    path = tmp_path / "a.png"
    Image.new("RGB", (40, 40), "gray").save(path)
    result = extract.process(str(path), "fa", Library())
    assert result["usable"] is False and result["ocr"] is None


def test_ocr_text_becomes_claims(tmp_path, monkeypatch):
    path = tmp_path / "b.png"
    textured(path)
    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(
        ocr,
        "_run",
        lambda image, lang, psm: "ما همیشه قربانی بودیم و کسی نشنید",
    )
    result = extract.process(str(path), "fa", Library())
    assert result["claims"] and result["usable"] is True
