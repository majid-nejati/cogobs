from PIL import Image, ImageDraw

from cogobs.l1.image.phash import dhash, hamming


def img(color=(30, 30, 30), box=None):
    image = Image.new("RGB", (64, 64), color)
    if box:
        ImageDraw.Draw(image).rectangle(box, fill=(255, 255, 255))
    return image


def test_same_image_zero():
    assert hamming(dhash(img()), dhash(img())) == 0


def test_structural_change_large():
    assert hamming(dhash(img()), dhash(img(box=(0, 0, 32, 64)))) > 8


def test_resistant_to_scale():
    big = img().resize((256, 256))
    assert hamming(dhash(img()), dhash(big)) <= 4
