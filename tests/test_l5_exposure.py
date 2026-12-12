import json

from cogobs.l5 import exposure


def test_load_missing_file_is_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(exposure, "PATH", tmp_path / "missing.json")
    assert exposure.load() == {}


def test_covers_requires_min_reach():
    data = {"op1": {"reach": 0}, "op2": {"reach": 1}}
    assert exposure.covers("op1", data) is False
    assert exposure.covers("op2", data) is True
    assert exposure.covers("missing", data) is False


def test_upgrade_e1_to_e2_when_covered():
    data = {"op1": {"reach": 2}}
    assert exposure.upgrade("E1", "op1", data) == "E2"
    assert exposure.upgrade("E1", "op9", data) == "E1"
    assert exposure.upgrade("E0", "op1", data) == "E0"
    assert exposure.upgrade("E2", "op1", data) == "E2"


def test_load_reads_json(monkeypatch, tmp_path):
    path = tmp_path / "exposure.json"
    path.write_text(json.dumps({"op1": {"reach": 3}}), encoding="utf-8")
    monkeypatch.setattr(exposure, "PATH", path)
    assert exposure.load() == {"op1": {"reach": 3}}
    assert exposure.covers("op1") is True
