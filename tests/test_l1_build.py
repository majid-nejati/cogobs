from PIL import Image, ImageDraw

from cogobs.l1.build import build
from cogobs.l1.dedupe import Deduper
from cogobs.l1.image import extract as image_extract
from cogobs.l1.image.templates import Library


def _busy(path):
    image = Image.new("RGB", (320, 320), color=(240, 240, 240))
    draw = ImageDraw.Draw(image)
    for index in range(0, 320, 16):
        draw.line((index, 0, index, 320), fill=(20, 20, 20), width=2)
        draw.line((0, index, 320, index), fill=(20, 20, 20), width=2)
    image.save(path)


def _doc(doc_id="d1", body="First claim. Second claim.", when="2026-01-01"):
    return {
        "id": doc_id,
        "lang": "en",
        "body": body,
        "published_at": when,
    }


def test_deduper_finds_near_hash():
    deduper = Deduper(threshold=2)
    deduper.add(0b1111, "u1")
    assert deduper.find(0b1101) == "u1"
    assert deduper.find(0b0000) is None


def test_build_text_units_and_instances():
    result = build([_doc()])
    assert len(result["units"]) == 2
    assert len(result["instances"]) == 2
    assert {unit["source"] for unit in result["units"]} == {"text"}
    assert all("unit_id" in unit for unit in result["units"])


def test_build_records_image_reports(tmp_path, monkeypatch):
    path = tmp_path / "shot.png"
    _busy(path)
    monkeypatch.setattr(image_extract.ocr, "available", lambda: True)
    monkeypatch.setattr(
        image_extract.ocr,
        "_run",
        lambda img, lang, psm: "Image only claim.",
    )
    result = build(
        [_doc(body="")],
        media={"d1": [str(path)]},
        lib=Library(),
    )
    assert len(result["units"]) == 1
    assert result["units"][0]["source"] == "image"
    assert result["assets"][0]["usable"] is True
    assert result["assets"][0]["path"] == str(path)
    assert result["assets"][0]["kind"] == "image"


def test_duplicate_claim_increments_count(tmp_path, monkeypatch):
    path = tmp_path / "shot.png"
    _busy(path)
    monkeypatch.setattr(image_extract.ocr, "available", lambda: True)
    monkeypatch.setattr(
        image_extract.ocr,
        "_run",
        lambda img, lang, psm: "Same claim.",
    )
    result = build(
        [_doc(body="Same claim.")],
        media={"d1": [str(path)]},
    )
    assert len(result["units"]) == 1
    assert result["units"][0]["n"] == 2
    assert len(result["instances"]) == 2
