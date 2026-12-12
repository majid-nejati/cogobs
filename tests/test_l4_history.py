import json

from cogobs.l4 import history


def test_effort_separates_directions():
    up, down = history.effort([0.1, 0.3, 0.5, 0.4, 0.2])
    assert up == [5.0, 5.0] and down == [10.0, 5.0]


def test_flat_series_no_effort():
    assert history.effort([0.5, 0.5]) == ([], [])


def test_append_and_series(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "PATH", tmp_path / "h.jsonl")
    history.append("r1", [{"operation_id": "o", "ti_raw": 0.4}])
    assert history.series("o") == [0.4]
    rows = [
        json.loads(line)
        for line in history.PATH.read_text(encoding="utf-8").splitlines()
    ]
    assert rows[0]["run_id"] == "r1"


def test_series_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "PATH", tmp_path / "nope.jsonl")
    assert history.series("x") == []
