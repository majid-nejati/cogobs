import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "predict.py"


def _write_jsonl(path, records):
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )


def _run_cli(*args):
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )


def test_auto_registers_eligible_operations_only_once(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "data" / "ledger.jsonl"
    trap = {
        "operation_id": "op-a",
        "stage": "consolidation",
        "lift": 1.8,
        "ti_raw": 0.4,
        "ti_geo": 0.74,
        "telemetry": {"docs_in_window": 3},
        "gate_clean": True,
        "evidence": "E0",
    }
    _write_jsonl(traps, [trap, trap])

    first = _run_cli("--auto", "--traps", traps, "--ledger", ledger)
    second = _run_cli("--auto", "--traps", traps, "--ledger", ledger)

    records = [
        json.loads(line)
        for line in ledger.read_text(encoding="utf-8").splitlines()
    ]
    assert first.returncode == second.returncode == 0
    assert len(records) == 1
    assert records[0]["horizon_days"] == 21
    assert records[0]["threshold"]["docs_at_registration"] == 3
    assert "21" in records[0]["claim"]
    assert records[0]["outcome"] is None


def test_auto_skips_low_ti(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text("", encoding="utf-8")
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-low-ti",
                "stage": "consolidation",
                "lift": 1.8,
                "ti_raw": 0.1,
                "ti_geo": 0.46,
                "telemetry": {"docs_in_window": 4},
                "gate_clean": True,
                "evidence": "E0",
            }
        ],
    )

    result = _run_cli("--auto", "--traps", traps, "--ledger", ledger)

    assert result.returncode == 0
    assert ledger.read_text(encoding="utf-8") == ""


def test_auto_uses_prediction_threshold_from_config(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    config = tmp_path / "dev.yaml"
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-configured-threshold",
                "stage": "consolidation",
                "lift": 1.8,
                "ti_raw": 0.5,
                "ti_geo": 0.79,
                "telemetry": {"docs_in_window": 4},
                "gate_clean": True,
                "evidence": "E0",
            }
        ],
    )
    config.write_text(
        f"extends: '{(ROOT / 'config' / 'dev.yaml').as_posix()}'\n"
        "l4:\n"
        "  pred_min_ti: 0.6\n",
        encoding="utf-8",
    )

    result = _run_cli(
        "--auto",
        "--traps",
        traps,
        "--ledger",
        ledger,
        "--config",
        config,
    )

    assert result.returncode == 0
    assert not ledger.exists()


def test_auto_skips_few_docs(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text("", encoding="utf-8")
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-few-docs",
                "stage": "consolidation",
                "lift": 1.8,
                "ti_raw": 0.5,
                "ti_geo": 0.79,
                "telemetry": {"docs_in_window": 1},
                "gate_clean": True,
                "evidence": "E0",
            }
        ],
    )

    result = _run_cli("--auto", "--traps", traps, "--ledger", ledger)

    assert result.returncode == 0
    assert ledger.read_text(encoding="utf-8") == ""


def test_auto_skips_existing_operation_and_horizon(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-a",
                "stage": "consolidation",
                "lift": 2.1,
                "ti_raw": 0.5,
                "ti_geo": 0.79,
                "telemetry": {"docs_in_window": 4},
                "gate_clean": True,
                "evidence": "E0",
            }
        ],
    )
    _write_jsonl(ledger, [{"operation_id": "op-a", "horizon_days": 21}])

    result = _run_cli("--auto", "--traps", traps, "--ledger", ledger)

    assert result.returncode == 0
    assert len(ledger.read_text(encoding="utf-8").splitlines()) == 1


def test_manual_registration_supports_horizon_override(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-manual",
                "stage": "seeding",
                "lift": 1.2,
                "ti_raw": 0.1,
                "ti_geo": 0.46,
                "telemetry": {"docs_in_window": 1},
            }
        ],
    )

    result = _run_cli(
        "--op",
        "op-manual",
        "--horizon",
        "5",
        "--traps",
        traps,
        "--ledger",
        ledger,
    )

    record = json.loads(ledger.read_text(encoding="utf-8").strip())
    assert result.returncode == 0
    assert record["horizon_days"] == 5
    assert "تا 5 روز" in record["claim"]


def test_manual_unknown_operation_returns_failure(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-a",
                "stage": "consolidation",
                "lift": 2.1,
                "ti_raw": 0.5,
                "ti_geo": 0.79,
                "telemetry": {"docs_in_window": 4},
            }
        ],
    )

    result = _run_cli(
        "--op",
        "nope",
        "--traps",
        traps,
        "--ledger",
        ledger,
    )

    assert result.returncode == 1
    assert "عملیات یافت نشد" in result.stdout


def test_auto_skips_dirty_gate(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text("", encoding="utf-8")
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-dirty",
                "stage": "consolidation",
                "lift": 1.8,
                "ti_raw": 0.5,
                "ti_geo": 0.79,
                "telemetry": {"docs_in_window": 4},
                "gate_clean": False,
                "evidence": "E1",
            }
        ],
    )

    result = _run_cli("--auto", "--traps", traps, "--ledger", ledger)

    assert result.returncode == 0
    assert ledger.read_text(encoding="utf-8") == ""


def test_auto_skips_insufficient_evidence(tmp_path):
    traps = tmp_path / "traps.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text("", encoding="utf-8")
    _write_jsonl(
        traps,
        [
            {
                "operation_id": "op-none",
                "stage": "consolidation",
                "lift": 1.8,
                "ti_raw": 0.5,
                "ti_geo": 0.79,
                "telemetry": {"docs_in_window": 4},
                "gate_clean": True,
                "evidence": "none",
            }
        ],
    )

    result = _run_cli("--auto", "--traps", traps, "--ledger", ledger)

    assert result.returncode == 0
    assert ledger.read_text(encoding="utf-8") == ""
