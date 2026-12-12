from PIL import Image, ImageDraw

from cogobs.l1.build import build
from cogobs.l1.image import ocr
from cogobs.l1.image.templates import Library

DOC = {
    "id": "d1",
    "lang": "fa",
    "published_at": "2026-01-01T00:00:00Z",
    "body": "جلسه ساعت 10 برگزار شد و صورت‌جلسه منتشر می‌شود.",
}


def textured(path):
    image = Image.new("RGB", (400, 300), "black")
    draw = ImageDraw.Draw(image)
    for index in range(0, 400, 10):
        draw.line([(index, 0), (index, 300)], fill="white")
    image.save(path)


def test_no_media_unchanged():
    assert build([DOC])["assets"] == []


def test_image_recorded(tmp_path):
    path = tmp_path / "a.png"
    textured(path)
    result = build([DOC], {DOC["id"]: [str(path)]}, Library())
    assert len(result["assets"]) == 1
    assert result["assets"][0]["kind"] == "image"


def test_unusable_image_no_units(tmp_path):
    path = tmp_path / "b.png"
    Image.new("RGB", (30, 30), "gray").save(path)
    result = build([DOC], {DOC["id"]: [str(path)]}, Library())
    assert result["assets"][0]["usable"] is False
    assert all(instance["source"] == "text" for instance in result["instances"])


def test_image_claims_tagged(tmp_path, monkeypatch):
    path = tmp_path / "c.png"
    textured(path)
    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(
        ocr,
        "_run",
        lambda image, lang, psm: "ما همیشه قربانی بودیم و کسی نشنید",
    )
    result = build([DOC], {DOC["id"]: [str(path)]}, Library())
    assert any(instance["source"] == "image" for instance in result["instances"])
