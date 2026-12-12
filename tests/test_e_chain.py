import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "e_chain.py"


def _write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def test_reports_next_step_and_blocked_products(tmp_path):
    traps = tmp_path / "traps.jsonl"
    instances = tmp_path / "instances.jsonl"
    documents = tmp_path / "docs.jsonl"
    exposure = tmp_path / "exposure.json"
    reports = tmp_path / "reports"
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op1",
                "units": ["u1", "u2"],
            }
        ],
    )
    _write_jsonl(
        instances,
        [
            {"unit_id": "u1", "document_id": "d1"},
            {"unit_id": "u2", "document_id": "d2"},
        ],
    )
    _write_jsonl(
        documents,
        [
            {"id": "d1", "source": "s1", "snapshot_hash": "h1"},
            {"id": "d2", "source": "s2", "snapshot_hash": "h2"},
        ],
    )
    exposure.write_text("{}", encoding="utf-8")

    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--traps",
            str(traps),
            "--instances",
            str(instances),
            "--documents",
            str(documents),
            "--exposure",
            str(exposure),
            "--reports",
            str(reports),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads((reports / "e_chain.json").read_text(encoding="utf-8"))
    assert report["n"] == 1
    assert report["by_next"]["E2"] == 1
    assert "op1" in result.stdout
    assert "E0" in result.stdout or "E1" in result.stdout
