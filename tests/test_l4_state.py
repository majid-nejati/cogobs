import json

import pytest

from cogobs.l4 import state


def test_load_returns_empty_state_when_file_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(state, "PATH", tmp_path / "data" / "trap_stages.json")

    assert state.load() == {}


def test_save_and_load_round_trip_creates_parent_directory(tmp_path, monkeypatch):
    path = tmp_path / "nested" / "trap_stages.json"
    monkeypatch.setattr(state, "PATH", path)
    value = {"op_a": {"stage": "consolidation", "up": 1, "down": 0}}

    state.save(value)

    assert json.loads(path.read_text(encoding="utf-8")) == value
    assert state.load() == value


def test_load_rejects_malformed_json(tmp_path, monkeypatch):
    path = tmp_path / "trap_stages.json"
    path.write_text("{", encoding="utf-8")
    monkeypatch.setattr(state, "PATH", path)

    with pytest.raises(json.JSONDecodeError):
        state.load()


def test_load_rejects_non_object_state(tmp_path, monkeypatch):
    path = tmp_path / "trap_stages.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(state, "PATH", path)

    with pytest.raises(TypeError, match="JSON object"):
        state.load()
