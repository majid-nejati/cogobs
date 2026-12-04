from __future__ import annotations

from typing import Protocol

from .embed import cosine


class Index(Protocol):
    def add_many(self, items: list[tuple[str, list[float], str]]) -> None: ...

    def query(self, lang: str, vec: list[float], k: int) -> list[tuple[float, str]]: ...


class LinearIndex:
    def __init__(self):
        self._rows: list[tuple[str, list[float], str]] = []

    def add_many(self, items: list[tuple[str, list[float], str]]) -> None:
        self._rows.extend(items)

    def query(self, lang: str, vec: list[float], k: int) -> list[tuple[float, str]]:
        if k < 1:
            raise ValueError("k must be positive")
        scored = [
            (cosine(vec, candidate), vector)
            for row_lang, candidate, vector in self._rows
            if row_lang == lang
        ]
        scored.sort(key=lambda result: (-result[0], result[1]))
        return [(round(score, 4), vector) for score, vector in scored[:k]]


def _format_vector(vector: list[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in vector) + "]"


class PgVectorIndex:
    def __init__(self, dsn: str, dim: int):
        if dim < 1:
            raise ValueError("Embedding dimension must be positive")
        import psycopg

        self.conn = psycopg.connect(dsn)
        self.dim = dim

    def add_many(self, items: list[tuple[str, list[float], str]]) -> None:
        with self.conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO seed_vec (lang, vec, vector) VALUES (%s, %s::vector, %s) "
                "ON CONFLICT (lang, vector) DO UPDATE SET vec = EXCLUDED.vec",
                [(lang, _format_vector(vector), vector_id) for lang, vector, vector_id in items],
            )
        self.conn.commit()

    def query(self, lang: str, vec: list[float], k: int) -> list[tuple[float, str]]:
        if k < 1:
            raise ValueError("k must be positive")
        if len(vec) != self.dim:
            raise ValueError(f"Expected a {self.dim}-dimensional query vector")
        with self.conn.cursor() as cursor:
            cursor.execute(
                "SELECT 1 - (vec <=> %s::vector) AS sim, vector FROM seed_vec "
                "WHERE lang = %s ORDER BY vec <=> %s::vector, vector LIMIT %s",
                (_format_vector(vec), lang, _format_vector(vec), k),
            )
            return [(round(score, 4), vector_id) for score, vector_id in cursor.fetchall()]

    def close(self) -> None:
        self.conn.close()
