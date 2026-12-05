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
        self._model_id = getattr(inner, "model_id", None)
        if not isinstance(self._model_id, str) or not self._model_id:
            self._model_id = (
                f"{type(inner).__module__}.{type(inner).__qualname__}|"
                f"{getattr(inner, 'url', '')}"
            )

    def _key(self, lang: str, text: str) -> str:
        raw = f"{self._model_id}|{self.dim}|{lang}|{text}".encode()
        return hashlib.sha256(raw).hexdigest()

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
        result: list[list[float] | None] = [None] * len(texts)
        pending: dict[str, tuple[str, list[int]]] = {}
        for index, text in enumerate(texts):
            key = self._key(lang, text)
            path = self.cache / f"{key}.json"
            if path.is_file():
                vector = json.loads(path.read_text(encoding="utf-8"))
                self._validate(vector)
                result[index] = vector
                self.hits += 1
            elif key in pending:
                pending[key][1].append(index)
                self.hits += 1
            else:
                pending[key] = (text, [index])

        if pending:
            batch_embed = getattr(self.inner, "embed_many", None)
            if callable(batch_embed):
                vectors = batch_embed(lang, [item[0] for item in pending.values()])
            else:
                vectors = [
                    self.inner.embed(lang, item[0]) for item in pending.values()
                ]
            if not isinstance(vectors, list) or len(vectors) != len(pending):
                raise ValueError("Embedder returned an invalid number of vectors")

            validated = []
            for vector in vectors:
                self._validate(vector)
                validated.append(vector)
            for (key, (_, indexes)), vector in zip(pending.items(), validated):
                path = self.cache / f"{key}.json"
                temporary = path.with_suffix(".tmp")
                temporary.write_text(json.dumps(vector), encoding="utf-8")
                temporary.replace(path)
                for index in indexes:
                    result[index] = vector
            self.calls += len(pending)

        if any(vector is None for vector in result):
            raise RuntimeError("Embedder failed to produce every requested vector")
        return [vector for vector in result if vector is not None]

    @property
    def hit_rate(self) -> float:
        return round(self.hits / max(1, self.hits + self.calls), 3)
