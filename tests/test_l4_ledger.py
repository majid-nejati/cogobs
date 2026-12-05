import json
from datetime import UTC, datetime, timedelta

from cogobs.l4.ledger import add, score, summary


def test_add_creates_prediction_and_summary(tmp_path):
    ledger_path = tmp_path / "ledger.jsonl"

    prediction_id = add(
        str(ledger_path),
        "operation-1",
        "ادعا",
        3,
        {"min_ti": 0.6},
    )
    record = json.loads(ledger_path.read_text(encoding="utf-8"))

    assert len(prediction_id) == 12
    assert record["prediction_id"] == prediction_id
    assert record["operation_id"] == "operation-1"
    assert record["outcome"] is None
    assert summary(str(ledger_path)) == {
        "n": 1,
        "scored": 0,
        "hit_rate": None,
        "overdue": 0,
    }


def test_score_updates_matching_record_and_summary(tmp_path):
    ledger_path = tmp_path / "ledger.jsonl"
    first = add(str(ledger_path), "op-1", "claim 1", 3, {})
    second = add(str(ledger_path), "op-2", "claim 2", 3, {})

    assert score(str(ledger_path), first, "hit")
    assert score(str(ledger_path), second, "miss")
    assert summary(str(ledger_path)) == {
        "n": 2,
        "scored": 2,
        "hit_rate": 0.5,
        "overdue": 0,
    }


def test_score_returns_false_for_unknown_prediction(tmp_path):
    ledger_path = tmp_path / "ledger.jsonl"
    add(str(ledger_path), "op-1", "claim", 3, {})
    before = ledger_path.read_text(encoding="utf-8")

    assert not score(str(ledger_path), "unknown", "hit")
    assert ledger_path.read_text(encoding="utf-8") == before


def test_summary_counts_only_unscored_overdue_records(tmp_path):
    ledger_path = tmp_path / "ledger.jsonl"
    now = datetime.now(UTC)
    records = [
        {
            "prediction_id": "overdue",
            "outcome": None,
            "due_at": (now - timedelta(days=1)).isoformat(),
        },
        {
            "prediction_id": "scored",
            "outcome": "miss",
            "due_at": (now - timedelta(days=1)).isoformat(),
        },
    ]
    ledger_path.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )

    assert summary(str(ledger_path)) == {
        "n": 2,
        "scored": 1,
        "hit_rate": 0.0,
        "overdue": 1,
    }


def test_summary_of_missing_ledger(tmp_path):
    assert summary(str(tmp_path / "missing.jsonl")) == {
        "n": 0,
        "scored": 0,
        "hit_rate": None,
        "overdue": 0,
    }


def test_add_and_score(tmp_path):
    path = str(tmp_path / "l.jsonl")
    prediction_id = add(path, "op1", "ادعا", 7, {"ti_raw": 0.5})

    assert score(path, prediction_id, "hit") is True
    assert summary(path)["hit_rate"] == 1.0


def test_summary_missing_file(tmp_path):
    assert summary(str(tmp_path / "nope.jsonl"))["n"] == 0


def test_score_unknown_id(tmp_path):
    assert score(str(tmp_path / "l.jsonl"), "zz", "hit") is False
