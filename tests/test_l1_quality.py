from PIL import Image, ImageDraw

from cogobs.l1.image.quality import check


def test_tiny_rejected():
    assert check(Image.new("RGB", (50, 50), "white"))["ok"] is False


def test_flat_rejected():
    assert check(Image.new("RGB", (400, 300), "gray"))["ok"] is False


def test_textured_accepted():
    image = Image.new("RGB", (400, 300), "black")
    draw = ImageDraw.Draw(image)
    for index in range(0, 400, 12):
        draw.line([(index, 0), (index, 300)], fill="white")
    assert check(image)["ok"] is True


def test_extreme_aspect_rejected():
    image = Image.new("RGB", (1000, 200), "black")
    ImageDraw.Draw(image).line([(0, 0), (1000, 200)], fill="white")
    assert check(image)["ok"] is False
