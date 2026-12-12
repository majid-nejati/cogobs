import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run():
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, "tools/ops_brief.py"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def prep(n_ids):
    (ROOT / "pack").mkdir(exist_ok=True)
    rows = "lang,slot,coder_id\n" + "".join(
        f"fa,{i},{'k' + str(i) if i <= n_ids else ''}\n" for i in range(1, 4)
    )
    (ROOT / "pack" / "coders.csv").write_text(rows, encoding="utf-8")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "run_summary.json").write_text(
        '{"backend_real": true}',
        encoding="utf-8",
    )
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "gates.json").write_text(
        json.dumps({"V1|fa": {"state": "open"}}),
        encoding="utf-8",
    )
    (ROOT / "reports" / "e_chain.json").write_text(
        '{"complete_e2": 0, "by_next": {}}',
        encoding="utf-8",
    )


def test_counts_filled_coders():
    prep(2)
    run()
    assert (
        json.loads((ROOT / "reports" / "brief.json").read_text(encoding="utf-8"))[
            "coders"
        ]
        == 2
    )


def test_blank_coders_not_counted():
    prep(1)
    run()
    assert (
        json.loads((ROOT / "reports" / "brief.json").read_text(encoding="utf-8"))[
            "coders"
        ]
        == 1
    )


def test_missing_file_is_zero():
    (ROOT / "pack" / "coders.csv").unlink(missing_ok=True)
    run()
    assert (
        json.loads((ROOT / "reports" / "brief.json").read_text(encoding="utf-8"))[
            "coders"
        ]
        == 0
    )
