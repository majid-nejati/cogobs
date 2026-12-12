import json
import os
import subprocess
import sys
from pathlib import Path

from cogobs.l5.product import MIN_OPS_PER_CLAIM

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l5_protection.py"


def _write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def _trap(operation_id, *, vectors=None, evidence="E3"):
    return {
        "operation_id": operation_id,
        "ready_vectors": vectors or ["V10.1"],
        "gate_clean": True,
        "langs": ["fa"],
        "evidence": evidence,
    }


def _run(tmp_path: Path, traps, langs=("fa",)):
    traps_path = tmp_path / "traps.jsonl"
    l4_path = tmp_path / "l4.json"
    cascade_path = tmp_path / "cascade.jsonl"
    exposure_path = tmp_path / "exposure.json"
    reports = tmp_path / "reports"
    _write_jsonl(traps_path, traps)
    l4_path.write_text(json.dumps({"run_id": "run-1"}), encoding="utf-8")
    _write_jsonl(cascade_path, [{"hidden": []}])
    exposure_path.write_text("{}", encoding="utf-8")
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
            str(traps_path),
            "--l4",
            str(l4_path),
            "--cascade",
            str(cascade_path),
            "--exposure",
            str(exposure_path),
            "--reports",
            str(reports),
            "--langs",
            *langs,
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return result, reports


def test_publishes_when_e3_claims_exist(tmp_path):
    traps = [_trap(f"o{i}", evidence="E3") for i in range(MIN_OPS_PER_CLAIM)]
    result, reports = _run(tmp_path, traps)
    assert result.returncode == 0, result.stderr
    product = json.loads(
        (reports / "product_protection_fa.json").read_text(encoding="utf-8")
    )
    assert product["status"] == "published"
    assert product["kind"] == "protection"
    assert product["provisional"] is True
    assert (reports / "products_protection_index.json").exists()


def test_exits_nonzero_without_publishable_claims(tmp_path):
    traps = [_trap(f"o{i}", evidence="E2") for i in range(MIN_OPS_PER_CLAIM)]
    result, reports = _run(tmp_path, traps)
    assert result.returncode == 1
    product = json.loads(
        (reports / "product_protection_fa.json").read_text(encoding="utf-8")
    )
    assert product["status"] == "partial"
