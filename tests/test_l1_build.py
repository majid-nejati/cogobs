from PIL import Image, ImageDraw

from cogobs.l1.build import build
from cogobs.l1.image import extract as image_extract
from cogobs.l1.image.templates import Library


def _busy(path):
    image = Image.new("RGB", (320, 320), color=(240, 240, 240))
    draw = ImageDraw.Draw(image)
    for index in range(0, 320, 16):
        draw.line((index, 0, index, 320), fill=(20, 20, 20), width=2)
        draw.line((0, index, 320, index), fill=(20, 20, 20), width=2)
    image.save(path)


def test_build_text_units_have_null_media():
    result = build(
        [{"id": "d1", "lang": "en", "body": "First claim. Second claim."}]
    )
    assert len(result["units"]) == 2
    assert all(unit["media"] is None for unit in result["units"])
    assert all("simhash" in unit for unit in result["units"])


def test_build_attaches_media_path_for_image_claims(tmp_path, monkeypatch):
    path = tmp_path / "shot.png"
    _busy(path)
    monkeypatch.setattr(image_extract.ocr, "available", lambda: True)
    monkeypatch.setattr(
        image_extract.ocr,
        "_run",
        lambda img, lang, psm: "Image only claim.",
    )
    result = build(
        [{"id": "d1", "lang": "en", "body": ""}],
        media={"d1": [str(path)]},
        lib=Library(),
    )
    assert len(result["units"]) == 1
    assert result["units"][0]["media"] == str(path)
    assert result["units"][0]["text"] == "Image only claim."


def test_duplicate_simhash_is_recorded(tmp_path, monkeypatch):
    path = tmp_path / "shot.png"
    _busy(path)
    monkeypatch.setattr(image_extract.ocr, "available", lambda: True)
    monkeypatch.setattr(
        image_extract.ocr,
        "_run",
        lambda img, lang, psm: "Same claim.",
    )
    result = build(
        [{"id": "d1", "lang": "en", "body": "Same claim."}],
        media={"d1": [str(path)]},
    )
    assert len(result["units"]) == 1
    assert result["duplicates"]
