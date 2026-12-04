from dataclasses import dataclass

from .index import Index, LinearIndex

KNN_ACCEPT = 0.72


@dataclass(frozen=True)
class Neighbor:
    vector: str
    sim: float


class KNN:
    def __init__(self, embedder: object, index: Index):
        self.embedder = embedder
        self.index = index

    @classmethod
    def from_seeds(
        cls, embedder: object, seeds: list[tuple[str, str, str]], index: Index | None = None
    ) -> "KNN":
        selected_index = index or LinearIndex()
        selected_index.add_many(
            [(lang, embedder.embed(lang, text), vector_id) for lang, text, vector_id in seeds]
        )
        return cls(embedder, selected_index)

    def top(self, lang: str, text: str, k: int = 5) -> list[Neighbor]:
        if k < 1:
            raise ValueError("k must be positive")
        vector = self.embedder.embed(lang, text)
        return [
            Neighbor(vector_id, score)
            for score, vector_id in self.index.query(lang, vector, k)
        ]
