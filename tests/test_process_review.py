import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from cogobs.l5 import process
from cogobs.taxonomy.loader import load

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(process, "REVIEWED", tmp_path / "r.json")
    process.reload_reviewed()
    yield
    process.reload_reviewed()


def _run(args):
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, "tools/review_process_map.py", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_reviewed_overrides_builtin():
    process.REVIEWED.write_text(
        json.dumps({"V7.1": {"1": 1.0}}),
        encoding="utf-8",
    )
    process.reload_reviewed()
    assert process.weights("V7.1") == {1: 1.0}


def test_fallback_when_absent():
    assert process.weights("V7.1") == {3: 1.0}


def test_emit_rows():
    (ROOT / "data").mkdir(exist_ok=True)
    result = _run([])
    assert result.returncode == 0, result.stderr
    rows = list(
        csv.DictReader(
            (ROOT / "data" / "process_map_review.csv").open(encoding="utf-8")
        )
    )
    assert len(rows) == len(load())
    assert all(row["final"] == "" for row in rows)


def test_ingest_normalizes():
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "process_map_review.csv").write_text(
        "vector,definition,current,final\nV7.1,x,P3:1.0,P1:2;P3:2\n",
        encoding="utf-8",
    )
    result = _run(["--ingest"])
    assert result.returncode == 0, result.stderr
    payload = json.loads(
        (ROOT / "data" / "process_map_reviewed.json").read_text(encoding="utf-8")
    )
    assert payload["V7.1"] == {"1": 0.5, "3": 0.5}


def test_ingest_rejects_bad_process():
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "process_map_review.csv").write_text(
        "vector,definition,current,final\nV7.1,x,P3:1.0,P9:1\n",
        encoding="utf-8",
    )
    result = _run(["--ingest"])
    assert result.returncode == 1
