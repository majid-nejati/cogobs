import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "trap_stages.py"


def _write_trap(path, ti_raw):
    path.write_text(
        json.dumps({"operation_id": "op_a", "ti_raw": ti_raw}) + "\n",
        encoding="utf-8",
    )


def _run_cli(traps, state, report):
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--traps",
            str(traps),
            "--state",
            str(state),
            "--report",
            str(report),
        ],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )


def test_initializes_and_persists_operation_stage(tmp_path):
    traps = tmp_path / "traps.jsonl"
    state = tmp_path / "data" / "trap_stages.json"
    report = tmp_path / "reports" / "transitions.json"
    _write_trap(traps, 0.4)

    result = _run_cli(traps, state, report)

    saved = json.loads(state.read_text(encoding="utf-8"))
    output = json.loads(report.read_text(encoding="utf-8"))
    assert result.returncode == 0
    assert saved["op_a"]["stage"] == "consolidation"
    assert saved["op_a"]["up"] == 0
    assert output == {
        "n": 1,
        "transitions": [],
        "stages": {"op_a": "consolidation"},
    }


def test_first_high_reading_initializes_stabilization(tmp_path):
    traps = tmp_path / "traps.jsonl"
    state = tmp_path / "data" / "trap_stages.json"
    report = tmp_path / "reports" / "transitions.json"
    _write_trap(traps, 0.9)

    result = _run_cli(traps, state, report)

    saved = json.loads(state.read_text(encoding="utf-8"))
    assert result.returncode == 0
    assert saved["op_a"]["stage"] == "stabilization"


def test_saved_upward_streak_transition_is_reported(tmp_path):
    traps = tmp_path / "traps.jsonl"
    state = tmp_path / "data" / "trap_stages.json"
    report = tmp_path / "reports" / "transitions.json"
    _write_trap(traps, 0.9)
    state.parent.mkdir(parents=True)
    state.write_text(
        json.dumps(
            {"op_a": {"stage": "seeding", "up": 2, "down": 0, "ti": 0.7}}
        ),
        encoding="utf-8",
    )

    result = _run_cli(traps, state, report)

    saved = json.loads(state.read_text(encoding="utf-8"))["op_a"]
    transitions = json.loads(report.read_text(encoding="utf-8"))["transitions"]
    assert result.returncode == 0
    assert saved["stage"] == "consolidation"
    assert transitions[0]["from"] == "seeding"
    assert transitions[0]["to"] == "consolidation"
    updated_trap = json.loads(traps.read_text(encoding="utf-8").strip())
    assert updated_trap["stage"] == "consolidation"


def test_dead_zone_resets_streak_without_transition(tmp_path):
    traps = tmp_path / "traps.jsonl"
    state = tmp_path / "data" / "trap_stages.json"
    report = tmp_path / "reports" / "transitions.json"
    _write_trap(traps, 0.45)
    state.parent.mkdir(parents=True)
    state.write_text(
        json.dumps(
            {"op_a": {"stage": "consolidation", "up": 1, "down": 1, "ti": 0.45}}
        ),
        encoding="utf-8",
    )

    result = _run_cli(traps, state, report)

    saved = json.loads(state.read_text(encoding="utf-8"))["op_a"]
    transitions = json.loads(report.read_text(encoding="utf-8"))["transitions"]
    assert result.returncode == 0
    assert saved["stage"] == "consolidation"
    assert (saved["up"], saved["down"]) == (0, 0)
    assert transitions == []


def test_transition_is_reported_after_repeated_high_readings(tmp_path):
    traps = tmp_path / "traps.jsonl"
    state = tmp_path / "data" / "trap_stages.json"
    report = tmp_path / "reports" / "transitions.json"
    _write_trap(traps, 0.4)
    assert _run_cli(traps, state, report).returncode == 0

    _write_trap(traps, 0.7)
    for _ in range(2):
        assert _run_cli(traps, state, report).returncode == 0
    waiting = json.loads(state.read_text(encoding="utf-8"))["op_a"]
    assert waiting["stage"] == "consolidation"
    assert waiting["up"] == 2

    result = _run_cli(traps, state, report)

    saved = json.loads(state.read_text(encoding="utf-8"))["op_a"]
    output = json.loads(report.read_text(encoding="utf-8"))
    assert result.returncode == 0
    assert saved["stage"] == "stabilization"
    assert output["transitions"][0]["from"] == "consolidation"
    assert output["transitions"][0]["to"] == "stabilization"
