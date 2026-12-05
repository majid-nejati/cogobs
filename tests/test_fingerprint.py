import json

import pytest

from cogobs.l2 import fingerprint


def _config():
    return {
        "backend": {
            "embedder": "http",
            "embed_dim": 1024,
            "embed_url": "http://127.0.0.1:8100/embed",
            "llm": "http",
            "llm_url": "http://127.0.0.1:8101/classify",
        }
    }


@pytest.fixture(autouse=True)
def isolate_fingerprint_file(tmp_path, monkeypatch):
    monkeypatch.setattr(fingerprint, "PATH", tmp_path / "backend_fingerprint.json")


def test_compute_changes_when_model_identity_changes():
    config = _config()

    original = fingerprint.compute(config, "embed-v1", "llm-v1")

    assert original == fingerprint.compute(config, "embed-v1", "llm-v1")
    assert original != fingerprint.compute(config, "embed-v2", "llm-v1")
    assert original != fingerprint.compute(config, "embed-v1", "llm-v2")


def test_write_read_and_mismatch():
    config = _config()

    assert fingerprint.read() is None
    assert fingerprint.mismatch(config, "embed-v1", "llm-v1") is None

    saved_fingerprint = fingerprint.write(config, "embed-v1", "llm-v1")
    record = fingerprint.read()

    assert record["fingerprint"] == saved_fingerprint
    assert record["embed_model"] == "embed-v1"
    assert record["llm_model"] == "llm-v1"
    assert json.loads(fingerprint.PATH.read_text(encoding="utf-8")) == record
    assert fingerprint.mismatch(config, "embed-v1", "llm-v1") is None
    assert "embed-v1/llm-v1" in fingerprint.mismatch(
        config, "embed-v2", "llm-v1"
    )


def test_mismatch_detects_backend_change():
    original_config = _config()
    fingerprint.write(original_config, "embed-v1", "llm-v1")
    changed_config = _config()
    changed_config["backend"]["embedder"] = "anchor"

    assert fingerprint.mismatch(changed_config, "embed-v1", "llm-v1")
