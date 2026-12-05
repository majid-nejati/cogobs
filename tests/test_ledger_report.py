import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "ledger_report.py"


def _write_jsonl(path, records):
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )


def _run_cli(*args):
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )


def _ledger_row(ti_geo, outcome, prediction_id):
    return {
        "prediction_id": prediction_id,
        "operation_id": "operation",
        "claim": "claim",
        "horizon_days": 7,
        "threshold": {"ti_geo": ti_geo},
        "made_at": "2026-01-01T00:00:00Z",
        "due_at": "2026-01-08T00:00:00Z",
        "outcome": outcome,
    }


def test_report_calculates_brier_and_bucket_hit_rates(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    output = tmp_path / "reports" / "ledger.json"
    _write_jsonl(
        ledger,
        [
            {"outcome": "miss", "threshold": {"ti_geo": 0.1}},
            {"outcome": "hit", "threshold": {"ti_geo": 0.8}},
            {"outcome": "hit", "threshold": {"ti_geo": 1.0}},
            {"outcome": "partial", "threshold": {"ti_geo": 0.5}},
            {"outcome": "void", "threshold": {}},
            {"outcome": None, "threshold": {}},
        ],
    )

    result = _run_cli("--ledger", ledger, "--output", output)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result.returncode == 0
    assert report["n"] == 6
    assert report["scored"] == 4
    assert report["brier"] == 0.0125
    assert report["buckets"][0]["hit_rate"] == 0.0
    assert report["buckets"][2]["hit_rate"] == 0.0
    assert report["buckets"][4]["hit_rate"] == 1.0
    assert report["monotone"] is True


def test_missing_ledger_writes_empty_report_and_fails_threshold(tmp_path):
    output = tmp_path / "ledger.json"

    result = _run_cli("--ledger", tmp_path / "missing.jsonl", "--output", output)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result.returncode == 1
    assert report["n"] == 0
    assert report["brier"] is None
    assert report["monotone"] is None


def test_monotonicity_is_undefined_with_only_one_populated_bucket(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    output = tmp_path / "ledger.json"
    _write_jsonl(
        ledger,
        [
            {"outcome": "hit", "threshold": {"ti_geo": 0.1}},
            {"outcome": "miss", "threshold": {"ti_geo": 0.15}},
        ],
    )

    _run_cli("--ledger", ledger, "--output", output)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert report["buckets"][0]["n"] == 2
    assert report["monotone"] is None


def test_scored_rows_require_valid_ti_geo(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    _write_jsonl(ledger, [{"outcome": "hit", "threshold": {}}])

    result = _run_cli(
        "--ledger",
        ledger,
        "--output",
        tmp_path / "ledger.json",
    )

    assert result.returncode != 0
    assert "ti_geo in [0, 1]" in result.stderr


def test_perfect_forecasts_have_low_brier(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    output = tmp_path / "ledger.json"
    _write_jsonl(
        ledger,
        [
            _ledger_row(0.9, "hit", "p1"),
            _ledger_row(0.1, "miss", "p2"),
        ],
    )

    result = _run_cli("--ledger", ledger, "--output", output)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result.returncode == 0
    assert report["brier"] < 0.05


def test_bad_forecasts_have_high_brier(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    output = tmp_path / "ledger.json"
    _write_jsonl(
        ledger,
        [
            _ledger_row(0.9, "miss", "p1"),
            _ledger_row(0.1, "hit", "p2"),
        ],
    )

    result = _run_cli("--ledger", ledger, "--output", output)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result.returncode == 1
    assert report["brier"] > 0.5


def test_partial_outcome_is_scored_as_half(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    output = tmp_path / "ledger.json"
    _write_jsonl(ledger, [_ledger_row(0.5, "partial", "p1")])

    result = _run_cli("--ledger", ledger, "--output", output)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result.returncode == 0
    assert report["scored"] == 1
    assert report["brier"] == 0.0


def test_unscored_predictions_are_ignored(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    output = tmp_path / "ledger.json"
    _write_jsonl(ledger, [_ledger_row(0.5, None, "p1")])

    result = _run_cli("--ledger", ledger, "--output", output)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result.returncode == 1
    assert report["scored"] == 0
    assert report["brier"] is None
