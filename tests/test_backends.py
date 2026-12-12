import pytest

from cogobs.l2 import backends
from cogobs.l2.backpressure import GuardedLLM
from cogobs.l2.budget import TokenBudget
from cogobs.l2.llm import HttpLLM


def test_check_validates_http_backend_health(monkeypatch):
    seen = []

    def fake_health(url, timeout):
        seen.append((url, timeout))
        return {"dim": 1024}

    monkeypatch.setattr(backends, "_health", fake_health)
    config = {
        "backend": {
            "embedder": "http",
            "health_url": "http://embed/health",
            "embed_dim": 1024,
            "llm": "http",
            "llm_health_url": "http://llm/health",
            "timeout_s": 5,
        }
    }

    backends.check(config)

    assert seen == [
        ("http://embed/health", 5),
        ("http://llm/health", 5),
    ]


def test_check_rejects_embedding_dimension_mismatch(monkeypatch):
    monkeypatch.setattr(backends, "_health", lambda *_: {"dim": 768})
    config = {
        "backend": {
            "embedder": "http",
            "health_url": "http://embed/health",
            "embed_dim": 1024,
            "llm": "mock",
        }
    }

    with pytest.raises(backends.BackendUnavailable, match="dim سرویس 768"):
        backends.check(config)


def test_build_index_accepts_embedder_and_config_database_url(monkeypatch):
    calls = []
    monkeypatch.setattr(
        backends,
        "PgVectorIndex",
        lambda dsn, dim: calls.append((dsn, dim)) or "index",
    )
    config = {
        "backend": {"index": "pgvector"},
        "database_url": "postgresql://localhost/cogobs",
    }

    result = backends.build_index(config, type("Embedder", (), {"dim": 768})())

    assert result == "index"
    assert calls == [("postgresql://localhost/cogobs", 768)]


def test_build_http_llm_uses_configured_budget_and_timeout(tmp_path):
    cache_dir = tmp_path / "llm-cache"
    config = {
        "backend": {
            "llm": "http",
            "llm_url": "http://llm/classify",
            "llm_budget": 500,
            "timeout_s": 7,
            "llm_model_id": "classifier-v2",
            "llm_cache_dir": cache_dir,
        }
    }

    llm = backends.build_llm(config)

    assert isinstance(llm, GuardedLLM)
    assert isinstance(llm.inner, HttpLLM)
    assert isinstance(llm.inner.budget, TokenBudget)
    assert llm.inner.budget.limit == 500
    assert llm.inner.timeout == 7
    assert llm.inner.model_id == "classifier-v2"
    assert llm.inner.cache_dir == cache_dir
    assert llm.fail_ratio == 0.5
    assert llm.cooldown_s == 60.0


def test_build_http_embedder_uses_configured_model_id(tmp_path):
    config = {
        "backend": {
            "embedder": "http",
            "embed_url": "http://embed/service",
            "embed_dim": 2,
            "embed_model_id": "embedding-v2",
            "cache_dir": tmp_path,
        }
    }

    embedder = backends.build_embedder(config, taxonomy=None)

    assert embedder.inner.model_id == "embedding-v2"
