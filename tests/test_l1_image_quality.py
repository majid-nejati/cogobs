from PIL import Image, ImageDraw

from cogobs.l1.image.quality import check


def _busy(size=(320, 320)) -> Image.Image:
    image = Image.new("RGB", size, color=(240, 240, 240))
    draw = ImageDraw.Draw(image)
    for index in range(0, size[0], 16):
        draw.line((index, 0, index, size[1]), fill=(20, 20, 20), width=2)
        draw.line((0, index, size[0], index), fill=(20, 20, 20), width=2)
    return image


def test_accepts_detailed_image():
    result = check(_busy())
    assert result["ok"] is True
    assert result["reasons"] == []
    assert result["size"] == [320, 320]


def test_rejects_small_image():
    result = check(_busy(size=(100, 100)))
    assert result["ok"] is False
    assert any("ابعاد کم" in reason for reason in result["reasons"])


def test_rejects_extreme_aspect():
    result = check(_busy(size=(900, 100)))
    assert result["ok"] is False
    assert "نسبت ابعاد افراطی" in result["reasons"]


def test_rejects_flat_blur():
    result = check(Image.new("RGB", (320, 320), color=(128, 128, 128)))
    assert result["ok"] is False
    assert "تاری/کم‌جزئیات" in result["reasons"]
