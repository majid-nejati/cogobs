import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "review_process_map.py"
TAXONOMY = ROOT / "data" / "vector_taxonomy.json"


def _run(args, cwd=None):
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd or ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_emit_writes_review_sheet(tmp_path):
    csv_path = tmp_path / "review.csv"
    result = _run(
        ["--csv", str(csv_path), "--taxonomy", str(TAXONOMY)],
    )
    assert result.returncode == 0, result.stderr
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert rows
    assert set(rows[0]) == {"vector", "definition", "current", "final"}
    assert rows[0]["current"].startswith("P")
    assert rows[0]["final"] == ""


def test_ingest_normalizes_and_writes_json(tmp_path):
    csv_path = tmp_path / "review.csv"
    out_path = tmp_path / "reviewed.json"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["vector", "definition", "current", "final"])
        writer.writerow(["V4.1", "def", "P5:1.0", "P1:1;P3:1"])
        writer.writerow(["V5.1", "def", "P1:0.6", ""])
    result = _run(
        ["--ingest", "--csv", str(csv_path), "--out", str(out_path)],
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert payload == {"V4.1": {"1": 0.5, "3": 0.5}}


def test_ingest_rejects_bad_final_chunks(tmp_path):
    csv_path = tmp_path / "review.csv"
    out_path = tmp_path / "reviewed.json"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["vector", "definition", "current", "final"])
        writer.writerow(["V4.1", "def", "P5:1.0", "badchunk;P9:1"])
    result = _run(
        ["--ingest", "--csv", str(csv_path), "--out", str(out_path)],
    )
    assert result.returncode == 1
    assert "خطای قالب" in result.stdout
