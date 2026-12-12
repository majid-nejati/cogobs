"""dHash ۶۴ بیتی. مقاوم به مقیاس، حساس به ساختار."""
from __future__ import annotations

from PIL import Image

BITS = 64


def dhash(img: Image.Image, size: int = 8) -> int:
    gray = img.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    pixels = list(gray.getdata())
    out = 0
    for row in range(size):
        base = row * (size + 1)
        for col in range(size):
            if pixels[base + col] < pixels[base + col + 1]:
                out |= 1 << (row * size + col)
    return out


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()
