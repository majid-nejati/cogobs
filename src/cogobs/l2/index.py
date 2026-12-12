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


def _fmt(vector: list[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in vector) + "]"


class PgVectorIndex:
    """نیازمند migrations/0002_seed_vec.sql و dim هم‌خوان با تنظیمات."""

    def __init__(self, dsn: str, dim: int, truncate: bool = True):
        import psycopg

        self.conn = psycopg.connect(dsn)
        self.dim = dim
        if truncate:
            with self.conn.cursor() as cur:
                cur.execute("TRUNCATE seed_vec")
            self.conn.commit()

    def add_many(self, items: list[tuple[str, list[float], str]]) -> None:
        with self.conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO seed_vec (lang, vector, vec) VALUES (%s, %s, %s::vector)",
                [(lang, vector_id, _fmt(vector)) for lang, vector, vector_id in items],
            )
        self.conn.commit()

    def query(
        self, lang: str, vec: list[float], k: int
    ) -> list[tuple[float, str]]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT 1 - (vec <=> %s::vector) AS sim, vector FROM seed_vec "
                "WHERE lang = %s ORDER BY vec <=> %s::vector LIMIT %s",
                (_fmt(vec), lang, _fmt(vec), k),
            )
            return [(round(score, 4), vector_id) for score, vector_id in cur.fetchall()]

    def count(self) -> int:
        with self.conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM seed_vec")
            return cur.fetchone()[0]

    def close(self) -> None:
        self.conn.close()
