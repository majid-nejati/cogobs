from __future__ import annotations

import json
import urllib.request
from collections.abc import Mapping

from .backpressure import GuardedLLM
from .budget import TokenBudget
from .embed import AnchorEmbedder, HttpEmbedder
from .embed_cache import CachedEmbedder
from .gates import GateBoard
from .index import LinearIndex, PgVectorIndex
from .knn import KNN
from .llm import HttpLLM, MockLLM


class BackendUnavailable(RuntimeError):
    pass


def _health(url: str, timeout: float) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            payload = json.loads(response.read())
        if not isinstance(payload, dict):
            raise TypeError("health response must be a JSON object")
        return payload
    except Exception as error:
        raise BackendUnavailable(f"سلامت سرویس پاسخ نداد: {url} — {error}") from error


def check(config: Mapping[str, object]) -> None:
    backend = config["backend"]
    timeout = backend.get("timeout_s", 30)
    if backend["embedder"] == "http":
        health = _health(backend["health_url"], timeout)
        if health.get("dim") != backend["embed_dim"]:
            raise BackendUnavailable(
                f"dim سرویس {health.get('dim')} با تنظیم "
                f"{backend['embed_dim']} نمی‌خواند"
            )
    if backend["llm"] == "http":
        _health(backend["llm_health_url"], timeout)


def build_embedder(config: Mapping[str, object], taxonomy: object):
    backend = config["backend"]
    name = backend["embedder"]
    if name == "http":
        embedder = HttpEmbedder(
            backend["embed_url"],
            backend["embed_dim"],
            timeout=backend.get("timeout_s", 30),
            model_id=backend.get("embed_model_id", ""),
        )
    elif name == "anchor":
        embedder = AnchorEmbedder(taxonomy)
    else:
        raise ValueError(f"Unknown embedding backend: {name}")
    return CachedEmbedder(embedder, backend.get("cache_dir", ".cache/embed"))


def build_index(config: Mapping[str, object], dim: object):
    backend = config["backend"]
    name = backend.get("index", "linear")
    if name == "pgvector":
        database_url = backend.get("dsn", config.get("database_url"))
        if not isinstance(database_url, str) or not database_url:
            raise ValueError("database_url is required for the pgvector index")
        dimension = getattr(dim, "dim", dim)
        if type(dimension) is not int:
            raise TypeError("Embedding dimension must be an integer")
        return PgVectorIndex(database_url, dimension)
    if name == "linear":
        return LinearIndex()
    raise ValueError(f"Unknown index backend: {name}")


def build_llm(cfg, embedder=None):
    backend = cfg["backend"]
    mock = MockLLM(embedder)
    if backend["llm"] != "http":
        return mock
    inner = HttpLLM(
        backend["llm_url"],
        TokenBudget(backend["llm_budget"]),
        timeout=backend.get("timeout_s", 30),
        model_id=backend.get("llm_model_id", ""),
        cache_dir=backend.get("llm_cache_dir", ".cache/llm"),
    )
    return GuardedLLM(
        inner,
        mock,
        max_concurrent=backend.get("max_concurrent", 4),
        fail_ratio=backend.get("fail_ratio", 0.5),
        cooldown_s=backend.get("cooldown_s", 60.0),
    )


def build_gates(
    config: Mapping[str, object], path: str = "data/gates.json"
) -> GateBoard:
    return GateBoard.from_file(
        path,
        alpha_min=config["gates"]["alpha_min"],
        min_support=config["gates"]["min_support"],
    )


def build_knn(
    embedder: object,
    seeds: list[tuple[str, str, str]],
    index: object | None = None,
) -> KNN:
    return KNN.from_seeds(embedder, seeds, index=index)


def describe(config: Mapping[str, object]) -> str:
    backend = config["backend"]
    return (
        f"{backend['embedder']}+{backend['llm']}+"
        f"{backend.get('index', 'linear')}"
    )


def is_real(config: Mapping[str, object]) -> bool:
    backend = config["backend"]
    return backend["embedder"] == "http" and backend["llm"] == "http"
