"""۶۴-بیتی SimHash روی n-gramهای نرمال‌شده."""
from __future__ import annotations

import hashlib

from cogobs.normalize import search

BITS = 64
GRAM = 3


def _grams(text: str) -> list[str]:
    padded = f"  {text}  "
    if len(padded) < GRAM:
        return [padded]
    return [
        padded[index : index + GRAM]
        for index in range(len(padded) - GRAM + 1)
    ]


def simhash(lang: str, text: str) -> int:
    normalized = search(lang, text)
    weights = [0] * BITS
    for gram in _grams(normalized):
        digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        for bit in range(BITS):
            if value & (1 << bit):
                weights[bit] += 1
            else:
                weights[bit] -= 1
    out = 0
    for bit, weight in enumerate(weights):
        if weight >= 0:
            out |= 1 << bit
    return out
