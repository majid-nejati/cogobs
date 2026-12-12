import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def w(rows):
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "cascade.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
    )


def run():
    return subprocess.run(
        [sys.executable, str(ROOT / "tools" / "fp_rate.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def r(i, acc, abst=False):
    return {"item_id": f"neg_{i}", "accepted": acc, "abstained": abst}


def test_rate_computed():
    w([r(1, ["V5.1"]), r(2, [])])
    run()
    assert json.loads((ROOT / "reports" / "fp_rate.json").read_text(encoding="utf-8"))[
        "fp_rate"
    ] == 0.5


def test_no_negatives_exits():
    w([{"item_id": "doc_x", "accepted": [], "abstained": False}])
    assert run().returncode == 1
