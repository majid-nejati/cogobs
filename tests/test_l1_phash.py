from PIL import Image

from cogobs.l1.image.phash import BITS, dhash, hamming


def _solid(color: int, size=(32, 32)) -> Image.Image:
    return Image.new("L", size, color=color)


def _gradient() -> Image.Image:
    image = Image.new("L", (32, 32))
    pixels = image.load()
    for y in range(32):
        for x in range(32):
            pixels[x, y] = x * 8
    return image


def test_bits_constant():
    assert BITS == 64


def test_identical_images_have_zero_hamming():
    image = _gradient()
    assert hamming(dhash(image), dhash(image.copy())) == 0


def test_scale_invariance_is_near_zero():
    image = _gradient()
    small = image.resize((16, 16))
    assert hamming(dhash(image), dhash(small)) <= 4


def test_different_structures_differ():
    left = _gradient()
    right = _solid(128)
    assert hamming(dhash(left), dhash(right)) > 0
