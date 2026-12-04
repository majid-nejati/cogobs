from pathlib import Path

import pytest

from cogobs.config import load, validate


ROOT = Path(__file__).resolve().parents[1]


def test_dev_config_inherits_base_values():
    config = load(str(ROOT / "config" / "dev.yaml"))

    assert config["version"] == 1
    assert config["langs"] == ["fa", "ar", "en"]
    assert config["database_url"].startswith("postgresql://")
    assert config["synthetic_only"] is True
    validate(config)


def test_config_inheritance_merges_nested_mappings(tmp_path):
    (tmp_path / "base.yaml").write_text(
        "backend:\n  embedder: anchor\n  llm: mock\n",
        encoding="utf-8",
    )
    (tmp_path / "child.yaml").write_text(
        "extends: base.yaml\nbackend:\n  llm: local\n",
        encoding="utf-8",
    )

    assert load(str(tmp_path / "child.yaml"))["backend"] == {
        "embedder": "anchor",
        "llm": "local",
    }


def test_config_validation_rejects_invalid_abstain_thresholds():
    config = load(str(ROOT / "config" / "dev.yaml"))
    config["abstain"]["floor"] = 0.8
    config["abstain"]["ceiling"] = 0.7

    with pytest.raises(ValueError, match="base thresholds"):
        validate(config)
