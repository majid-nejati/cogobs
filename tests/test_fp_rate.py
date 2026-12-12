import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "fp_rate.py"


def test_fp_rate_report(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "cascade.jsonl").write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "item_id": "neg_00001",
                        "accepted": ["V8.1"],
                        "abstained": False,
                    }
                ),
                json.dumps(
                    {
                        "item_id": "neg_00002",
                        "accepted": [],
                        "abstained": True,
                    }
                ),
                json.dumps(
                    {
                        "item_id": "d1",
                        "accepted": ["V1.1"],
                        "abstained": False,
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads((reports / "fp_rate.json").read_text(encoding="utf-8"))
    assert report == {
        "n_negative": 2,
        "n_flagged": 1,
        "fp_rate": 0.5,
        "by_family": {"V8": 1},
        "abstention_rate": 0.5,
    }
    assert "1/2 = 50%" in result.stdout


def test_fp_rate_requires_negatives(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "cascade.jsonl").write_text(
        json.dumps({"item_id": "d1", "accepted": [], "abstained": True}) + "\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode != 0
    assert "پیکرهٔ منفی" in result.stderr
