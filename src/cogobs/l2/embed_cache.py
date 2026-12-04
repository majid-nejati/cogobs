from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


class CachedEmbedder:
    def __init__(self, inner: object, cache_dir: str | Path = ".cache/embed"):
        self.inner = inner
        self.dim = inner.dim
        self.ids = getattr(inner, "ids", None)
        self.cache = Path(cache_dir)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.hits = 0
        self.calls = 0
        self._signature = (
            f"{type(inner).__module__}.{type(inner).__qualname__}|"
            f"{getattr(inner, 'url', '')}|{self.dim}"
        )

    def _key(self, lang: str, text: str) -> str:
        return hashlib.sha256(f"{self._signature}|{lang}|{text}".encode()).hexdigest()

    def embed(self, lang: str, text: str) -> list[float]:
        path = self.cache / f"{self._key(lang, text)}.json"
        if path.is_file():
            vector = json.loads(path.read_text(encoding="utf-8"))
            self._validate(vector)
            self.hits += 1
            return vector
        vector = self.inner.embed(lang, text)
        self._validate(vector)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(vector), encoding="utf-8")
        temporary.replace(path)
        self.calls += 1
        return vector

    def _validate(self, vector: object) -> None:
        if (
            not isinstance(vector, list)
            or len(vector) != self.dim
            or any(
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
                for value in vector
            )
        ):
            raise ValueError("Embedder returned an invalid vector")

    def embed_many(self, lang: str, texts: list[str]) -> list[list[float]]:
        return [self.embed(lang, text) for text in texts]

    @property
    def hit_rate(self) -> float:
        return round(self.hits / max(1, self.hits + self.calls), 3)
