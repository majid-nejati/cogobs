import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "score_predictions.py"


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


@pytest.mark.parametrize("outcome", ["hit", "miss", "partial", "void"])
def test_cli_scores_valid_outcomes(tmp_path, outcome):
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(
        json.dumps({"prediction_id": "p1", "outcome": None}) + "\n",
        encoding="utf-8",
    )

    result = _run_cli("--id", "p1", "--outcome", outcome, "--ledger", ledger)

    record = json.loads(ledger.read_text(encoding="utf-8").strip())
    assert result.returncode == 0
    assert record["outcome"] == outcome
    assert "scored_at" in record


def test_cli_rejects_invalid_outcome(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(
        json.dumps({"prediction_id": "p1", "outcome": None}) + "\n",
        encoding="utf-8",
    )

    result = _run_cli("--id", "p1", "--outcome", "unknown", "--ledger", ledger)

    assert result.returncode == 2
    assert "invalid choice" in result.stderr
    assert json.loads(ledger.read_text(encoding="utf-8"))["outcome"] is None


def test_cli_returns_failure_for_unknown_prediction(tmp_path):
    result = _run_cli(
        "--id",
        "missing",
        "--outcome",
        "hit",
        "--ledger",
        tmp_path / "missing.jsonl",
    )

    assert result.returncode == 1
    assert "شناسهٔ پیش‌بینی یافت نشد" in result.stderr
