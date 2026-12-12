import json

import pytest

from cogobs.l4 import history


def test_new_run_is_unique_and_timestamp_prefixed():
    first, second = history.new_run(), history.new_run()

    assert first != second
    assert first[8] == "T"
    assert "-" in first


def test_append_and_series_are_append_only(tmp_path, monkeypatch):
    path = tmp_path / "data" / "traps_history.jsonl"
    monkeypatch.setattr(history, "PATH", path)

    assert history.series("op_a") == []

    n = history.append(
        "run-1",
        [
            {"operation_id": "op_a", "ti_raw": 0.2},
            {"operation_id": "op_b", "ti_raw": 0.4},
        ],
    )
    history.append("run-2", [{"operation_id": "op_a", "ti_raw": 0.5}])

    assert n == 2
    assert history.series("op_a") == [0.2, 0.5]
    assert history.series("op_b") == [0.4]

    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [row["run_id"] for row in rows] == ["run-1", "run-1", "run-2"]
    assert all("at" in row for row in rows)


def test_effort_separates_construct_and_dismantle():
    up, down = history.effort([0.1, 0.3, 0.2, 0.2, 0.4])

    assert up == [pytest.approx(5.0), pytest.approx(5.0)]
    assert down == [pytest.approx(10.0)]


def test_effort_ignores_flat_and_short_series():
    assert history.effort([0.5]) == ([], [])
    assert history.effort([0.5, 0.5]) == ([], [])
