from __future__ import annotations

from collections.abc import Mapping

from .budget import TokenBudget
from .embed import AnchorEmbedder, HttpEmbedder
from .embed_cache import CachedEmbedder
from .gates import GateBoard
from .index import LinearIndex, PgVectorIndex
from .knn import KNN
from .llm import HttpLLM, MockLLM


def build_embedder(config: Mapping[str, object], taxonomy: object):
    backend = config["backend"]
    name = backend["embedder"]
    if name == "anchor":
        embedder = AnchorEmbedder(taxonomy)
    elif name == "http":
        embedder = HttpEmbedder(backend["embed_url"], backend["embed_dim"])
    else:
        raise ValueError(f"Unknown embedding backend: {name}")
    cache_dir = backend.get("cache_dir")
    return CachedEmbedder(embedder, cache_dir) if cache_dir else embedder


def build_index(config: Mapping[str, object], embedder: object):
    backend = config["backend"]
    name = backend.get("index", "linear")
    if name == "linear":
        return LinearIndex()
    if name == "pgvector":
        database_url = config.get("database_url")
        if not isinstance(database_url, str) or not database_url:
            raise ValueError("database_url is required for the pgvector index")
        return PgVectorIndex(database_url, embedder.dim)
    raise ValueError(f"Unknown index backend: {name}")


def build_llm(config: Mapping[str, object]):
    backend = config["backend"]
    name = backend["llm"]
    if name == "mock":
        return MockLLM()
    if name == "http":
        return HttpLLM(
            backend["llm_url"],
            TokenBudget(backend["llm_budget"]),
        )
    raise ValueError(f"Unknown LLM backend: {name}")


def build_gates(config: Mapping[str, object], path: str = "data/gates.json") -> GateBoard:
    return GateBoard.from_file(
        path,
        alpha_min=config["gates"]["alpha_min"],
        u_p_given_v_min=config["gates"]["u_p_given_v_min"],
    )


def build_knn(embedder: object, seeds: list[tuple[str, str, str]], index=None) -> KNN:
    return KNN.from_seeds(embedder, seeds, index=index)
