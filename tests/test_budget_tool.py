import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "budget.py"


def _run(tmp_path, *args):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=tmp_path,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )


def test_budget_uses_doctor_latency_and_reports_large_runs(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "backend_doctor.json").write_text(
        json.dumps({"p95_ms": 50000}),
        encoding="utf-8",
    )

    result = _run(tmp_path, "1000", "5")

    assert result.returncode == 0
    assert "2100 فراخوانی" in result.stdout
    assert "29.2 ساعت" in result.stdout
    assert "11429 توکن" in result.stdout
    assert "0.06 واحد پول" in result.stdout
    assert "بیش از یک روز تک‌رشته" in result.stdout


def test_missing_doctor_report_has_actionable_error(tmp_path):
    result = _run(tmp_path)

    assert result.returncode == 1
    assert "اول make backend-doctor" in result.stderr
