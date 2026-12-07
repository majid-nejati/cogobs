import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l4.py"


def _write_jsonl(path, records):
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )


def test_cli_uses_current_l3_and_cascade_schemas(tmp_path):
    edges = tmp_path / "edges.json"
    cascade = tmp_path / "cascade.jsonl"
    output = tmp_path / "data" / "traps.jsonl"
    report = tmp_path / "reports" / "l4.json"
    state = tmp_path / "data" / "trap_stages.json"
    edges.write_text(
        json.dumps(
            [
                {"source": "V13.1", "target": "V13.4", "lift": 1.8},
                {"source": "V6.1", "target": "V6.2", "lift": 1.6},
                {"source": "V12.2", "target": "V12.5", "lift": 1.4},
            ]
        ),
        encoding="utf-8",
    )
    _write_jsonl(
        cascade,
        [
            {
                "id": "u1",
                "doc_id": "d1",
                "timestamp": "2026-01-01T10:00:00Z",
                "vectors": ["V13.1"],
            },
            {
                "id": "u2",
                "doc_id": "d1",
                "timestamp": "2026-01-01T10:10:00Z",
                "vectors": ["V13.4"],
            },
            {
                "id": "u3",
                "doc_id": "d2",
                "timestamp": "2026-01-01T11:00:00Z",
                "vectors": ["V13.1", "V13.4"],
            },
            {
                "id": "u4",
                "doc_id": "d3",
                "timestamp": "2026-01-01T12:00:00Z",
                "vectors": ["V6.1", "V6.2"],
            },
            {
                "id": "u5",
                "doc_id": "d4",
                "timestamp": "2026-01-01T13:00:00Z",
                "vectors": ["V6.1", "V6.2"],
            },
            {
                "id": "u6",
                "doc_id": "d5",
                "timestamp": "2026-01-01T14:00:00Z",
                "vectors": ["V12.2", "V12.5"],
            },
            {
                "id": "u7",
                "doc_id": "d6",
                "timestamp": "2026-01-01T15:00:00Z",
                "vectors": ["V12.2", "V12.5"],
            },
        ],
    )
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"

    subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--edges",
            str(edges),
            "--cascade",
            str(cascade),
            "--output",
            str(output),
            "--report",
            str(report),
            "--state",
            str(state),
            "--ledger",
            str(tmp_path / "missing-ledger.jsonl"),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )

    traps = [
        json.loads(line)
        for line in output.read_text(encoding="utf-8").splitlines()
    ]
    pair_operation = next(
        trap for trap in traps if trap["edge_vectors"] == ["V13.1", "V13.4"]
    )
    assert pair_operation["telemetry"]["docs_in_window"] == 2
    assert pair_operation["telemetry"]["distinct_sources"] == 2
    assert pair_operation["telemetry"]["mean_instances_per_doc"] == 1.5
    assert pair_operation["telemetry"]["median_gap_min"] == 30
    assert pair_operation["eta"]["eta"] is None

    result = json.loads(report.read_text(encoding="utf-8"))
    assert result["n_operations"] == 3
    assert result["dimensionality"]["ok"] in {True, False}
    assert result["ledger"]["n"] == 0
    assert any("construct/dismantle" in note for note in result["proxy_notes"])
    assert not state.exists()
    assert all(trap["stage_source"] == "initial" for trap in traps)


def test_cli_rejects_cascade_rows_without_vectors(tmp_path):
    edges = tmp_path / "edges.json"
    cascade = tmp_path / "cascade.jsonl"
    edges.write_text(
        json.dumps([{"source": "V1.1", "target": "V1.2", "lift": 1.5}]),
        encoding="utf-8",
    )
    _write_jsonl(cascade, [{"id": "u1", "doc_id": "d1"}])
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--edges",
            str(edges),
            "--cascade",
            str(cascade),
            "--output",
            str(tmp_path / "traps.jsonl"),
            "--report",
            str(tmp_path / "l4.json"),
        ],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )

    assert result.returncode != 0
    assert "is missing vectors" in result.stderr


def test_cli_generates_traps_without_registering_predictions(tmp_path):
    edges = tmp_path / "edges.json"
    cascade = tmp_path / "cascade.jsonl"
    ledger = tmp_path / "data" / "prediction_ledger.jsonl"
    output = tmp_path / "traps.jsonl"
    report = tmp_path / "l4.json"
    state = tmp_path / "trap_stages.json"
    config = tmp_path / "dev.yaml"
    edges.write_text(
        json.dumps(
            [{"source": "V13.1", "target": "V13.4", "lift": 1.8, "window": 0}]
        ),
        encoding="utf-8",
    )
    vectors = [
        "V13.1",
        "V13.2",
        "V13.4",
        "V6.1",
        "V6.2",
        "V6.3",
        "V8.4",
        "V10.4",
        "V10.5",
        "V12.2",
        "V12.5",
        "V14.2",
        "V14.4",
    ]
    _write_jsonl(
        cascade,
        [
            {
                "id": f"u{index}",
                "doc_id": f"d{index}",
                "timestamp": f"2026-01-{index + 1:02d}T00:00:00Z",
                "vectors": vectors,
            }
            for index in range(6)
        ],
    )
    state.write_text(
        json.dumps(
            {
                "op_V13.1_V13.4": {
                    "stage": "seeding",
                    "up": 2,
                    "down": 0,
                    "ti": 0.1,
                    "reason": "",
                }
            }
        ),
        encoding="utf-8",
    )
    config.write_text(
        f"extends: '{(ROOT / 'config' / 'dev.yaml').as_posix()}'\n"
        "l4:\n"
        "  seeding: 0.1\n"
        "  consolidation: 0.2\n"
        "  margin: 0.01\n"
        "  up_runs: 3\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"

    subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--edges",
            str(edges),
            "--cascade",
            str(cascade),
            "--output",
            str(output),
            "--report",
            str(report),
            "--state",
            str(state),
            "--config",
            str(config),
            "--ledger",
            str(ledger),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )

    trap = json.loads(output.read_text(encoding="utf-8").strip())
    assert trap["ti_raw"] >= 0.30
    assert trap["stage"] == "seeding"
    assert trap["stage_source"] == "recorded"
    assert json.loads(state.read_text(encoding="utf-8"))[trap["operation_id"]]["up"] == 2
    assert not ledger.exists()
    result = json.loads(report.read_text(encoding="utf-8"))
    assert result["ledger"]["n"] == 0

    transitions = tmp_path / "stage_transitions.json"
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools" / "trap_stages.py"),
            "--traps",
            str(output),
            "--state",
            str(state),
            "--report",
            str(transitions),
            "--config",
            str(config),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )
    updated_trap = json.loads(output.read_text(encoding="utf-8").strip())
    assert updated_trap["stage"] == "consolidation"
    assert json.loads(state.read_text(encoding="utf-8"))[trap["operation_id"]]["up"] == 0


def test_run_l4_does_not_advance_saved_hysteresis_state(tmp_path):
    edges = tmp_path / "edges.json"
    cascade = tmp_path / "cascade.jsonl"
    output = tmp_path / "traps.jsonl"
    report = tmp_path / "l4.json"
    state = tmp_path / "trap_stages.json"
    edges.write_text(
        json.dumps([{"source": "V1.1", "target": "V1.2", "lift": 1.5}]),
        encoding="utf-8",
    )
    _write_jsonl(
        cascade,
        [
            {"id": "u1", "doc_id": "d1", "vectors": ["V1.1", "V1.2"]},
            {"id": "u2", "doc_id": "d2", "vectors": ["V1.1", "V1.2"]},
        ],
    )
    state_data = {
        "op_V1.1_V1.2": {
            "stage": "seeding",
            "up": 2,
            "down": 0,
            "ti": 0.7,
            "reason": "",
        }
    }
    state.write_text(json.dumps(state_data), encoding="utf-8")
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--edges",
            str(edges),
            "--cascade",
            str(cascade),
            "--output",
            str(output),
            "--report",
            str(report),
            "--state",
            str(state),
        ],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(state.read_text(encoding="utf-8")) == state_data
    trap = json.loads(output.read_text(encoding="utf-8").strip())
    assert trap["stage"] == "seeding"
    assert trap["stage_source"] == "recorded"
