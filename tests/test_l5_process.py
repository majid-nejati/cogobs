import json

from cogobs.l5 import process
from cogobs.l5.process import OVERRIDE, reload_reviewed, weights


def test_override_beats_family_default():
    reload_reviewed()
    assert weights("V4.1") == {5: 1.0}
    assert weights("V12.5") == OVERRIDE["V12.5"]


def test_family_default_for_plain_vector():
    reload_reviewed()
    assert weights("V5.1") == {1: 0.6, 6: 0.4}


def test_unknown_family_falls_back_to_evidence_weighting():
    reload_reviewed()
    assert weights("V99.1") == {3: 1.0}


def test_reviewed_file_beats_override(monkeypatch, tmp_path):
    path = tmp_path / "process_map_reviewed.json"
    path.write_text(
        json.dumps({"V4.1": {"1": 1.0}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(process, "REVIEWED", path)
    reload_reviewed()
    assert weights("V4.1") == {1: 1.0}
    reload_reviewed()


def test_missing_reviewed_file_is_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(process, "REVIEWED", tmp_path / "missing.json")
    reload_reviewed()
    assert process.reviewed() == {}
    assert weights("V4.1") == OVERRIDE["V4.1"]
    reload_reviewed()
