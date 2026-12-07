import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l4.py"


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )


def _setup(tmp_path, sources=("s1", "s2")):
    edges = tmp_path / "edges.json"
    cascade = tmp_path / "cascade.jsonl"
    documents = tmp_path / "documents.jsonl"
    traps = tmp_path / "traps.jsonl"
    report = tmp_path / "l4.json"
    state = tmp_path / "trap_stages.json"
    ledger = tmp_path / "ledger.jsonl"

    edges.write_text(
        json.dumps(
            [{"source": "V5.1", "target": "V8.1", "lift": 2.5}]
        ),
        encoding="utf-8",
    )
    _write(
        cascade,
        [
            {
                "id": f"u{index}",
                "doc_id": f"d{index}",
                "timestamp": f"2026-01-01T0{index}:00:00Z",
                "accepted": ["V5.1", "V8.1"],
            }
            for index in (1, 2)
        ],
    )
    _write(
        documents,
        [
            {"id": f"d{index}", "source": source}
            for index, source in enumerate(sources, start=1)
        ],
    )
    return {
        "edges": edges,
        "cascade": cascade,
        "documents": documents,
        "traps": traps,
        "report": report,
        "state": state,
        "ledger": ledger,
    }


def _run(paths, *extra):
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    args = [
        sys.executable,
        str(SCRIPT),
        "--edges",
        str(paths["edges"]),
        "--cascade",
        str(paths["cascade"]),
        "--documents",
        str(paths["documents"]),
        "--output",
        str(paths["traps"]),
        "--report",
        str(paths["report"]),
        "--state",
        str(paths["state"]),
        "--ledger",
        str(paths["ledger"]),
        *extra,
    ]
    return subprocess.run(
        args,
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )


def _trap(paths):
    return json.loads(paths["traps"].read_text(encoding="utf-8").strip())


def test_lift_is_carried_to_trap(tmp_path):
    paths = _setup(tmp_path)

    result = _run(paths)

    assert result.returncode == 0
    assert _trap(paths)["lift"] == 2.5


def test_distinct_sources_are_read_from_documents(tmp_path):
    paths = _setup(tmp_path)

    result = _run(paths)

    assert result.returncode == 0
    assert _trap(paths)["telemetry"]["distinct_sources"] == 2


def test_repeated_source_is_flagged_in_strict_mode(tmp_path):
    paths = _setup(tmp_path, sources=("s1", "s1"))

    result = _run(paths, "--strict")

    assert result.returncode == 1
    assert "منبع یکتا" in result.stdout


def test_stage_is_read_from_saved_state(tmp_path):
    paths = _setup(tmp_path)
    paths["state"].write_text(
        json.dumps(
            {
                "op_V5.1_V8.1": {
                    "stage": "stabilization",
                    "up": 0,
                    "down": 0,
                    "ti": 0.9,
                }
            }
        ),
        encoding="utf-8",
    )

    result = _run(paths)

    assert result.returncode == 0
    trap = _trap(paths)
    assert trap["stage"] == "stabilization"
    assert trap["stage_source"] == "recorded"


def test_run_l4_does_not_write_stage_state(tmp_path):
    paths = _setup(tmp_path)

    result = _run(paths)

    assert result.returncode == 0
    assert not paths["state"].exists()
