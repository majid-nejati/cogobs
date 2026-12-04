from __future__ import annotations

import json
import math
import urllib.request
from collections.abc import Sequence
from typing import Protocol

from cogobs import normalize

_GRAM_SIZE = 3


def _grams(text: str) -> set[str]:
    if not text:
        return set()
    normalized = f"  {text}  "
    return {
        normalized[index : index + _GRAM_SIZE]
        for index in range(max(0, len(normalized) - _GRAM_SIZE + 1))
    }


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


class Embedder(Protocol):
    dim: int

    def embed(self, lang: str, text: str) -> list[float]: ...


class AnchorEmbedder:
    def __init__(self, taxonomy: object):
        self.ids = sorted(taxonomy._v)
        self.dim = len(self.ids)
        self._anchors = []
        for vector_id in self.ids:
            exemplars = taxonomy.get(vector_id).exemplars
            texts = [
                exemplar
                for lang in ("fa", "ar", "en")
                for exemplar in (
                    exemplars[lang] if isinstance(exemplars[lang], list) else [exemplars[lang]]
                )
            ]
            self._anchors.append([_grams(text) for text in texts])

    def embed(self, lang: str, text: str) -> list[float]:
        if lang not in {"fa", "ar", "en"}:
            raise ValueError(f"Unsupported language: {lang}")
        grams = _grams(normalize.search(lang, text))
        return [
            max((_jaccard(grams, anchor) for anchor in anchors), default=0.0)
            for anchors in self._anchors
        ]


class HttpEmbedder:
    def __init__(self, url: str, dim: int = 1024):
        if dim < 1:
            raise ValueError("Embedding dimension must be positive")
        self.url, self.dim = url, dim

    def embed(self, lang: str, text: str) -> list[float]:
        request = urllib.request.Request(
            self.url,
            data=json.dumps({"lang": lang, "text": text}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read())
        vector = payload.get("vector") if isinstance(payload, dict) else None
        if not isinstance(vector, list) or len(vector) != self.dim:
            raise ValueError(f"Embedding service must return exactly {self.dim} values")
        result = [float(value) for value in vector]
        if any(not math.isfinite(value) for value in result):
            raise ValueError("Embedding service returned a non-finite value")
        norm = math.sqrt(sum(value * value for value in result))
        if norm == 0:
            raise ValueError("Embedding service returned a zero vector")
        return [value / norm for value in result]


def cosine(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Cannot compare vectors with different dimensions")
    dot = sum(x * y for x, y in zip(left, right))
    norm_left = math.sqrt(sum(x * x for x in left))
    norm_right = math.sqrt(sum(y * y for y in right))
    if norm_left == 0 or norm_right == 0:
        return 0.0
    return dot / (norm_left * norm_right)
