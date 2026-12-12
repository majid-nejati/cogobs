import json
import os
import subprocess
import sys
from pathlib import Path

from cogobs.l5.product import MIN_OPS_PER_CLAIM

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l5_influence.py"


def _write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def _trap(operation_id, *, vectors=None, evidence="E1"):
    return {
        "operation_id": operation_id,
        "ready_vectors": vectors or ["V5.1"],
        "gate_clean": True,
        "langs": ["fa"],
        "evidence": evidence,
    }


def _run(tmp_path: Path, traps, exposure, langs=("fa",)):
    traps_path = tmp_path / "traps.jsonl"
    l4_path = tmp_path / "l4.json"
    cascade_path = tmp_path / "cascade.jsonl"
    exposure_path = tmp_path / "exposure.json"
    reports = tmp_path / "reports"
    _write_jsonl(traps_path, traps)
    l4_path.write_text(json.dumps({"run_id": "run-1"}), encoding="utf-8")
    _write_jsonl(cascade_path, [{"hidden": []}])
    if exposure is None:
        pass
    else:
        exposure_path.write_text(
            json.dumps(exposure, ensure_ascii=False),
            encoding="utf-8",
        )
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


def test_publishes_when_exposure_covers_ops(tmp_path):
    traps = [_trap(f"o{i}") for i in range(MIN_OPS_PER_CLAIM)]
    exposure = {f"o{i}": {"reach": 1} for i in range(MIN_OPS_PER_CLAIM)}
    result, reports = _run(tmp_path, traps, exposure)
    assert result.returncode == 0, result.stderr
    product = json.loads(
        (reports / "product_influence_fa.json").read_text(encoding="utf-8")
    )
    assert product["status"] == "published"
    assert product["provisional"] is False
    assert product["claims"][0]["evidence"] == "E2"
    assert (reports / "products_influence_index.json").exists()


def test_partial_without_exposure_file(tmp_path):
    traps = [_trap(f"o{i}") for i in range(MIN_OPS_PER_CLAIM)]
    result, reports = _run(tmp_path, traps, exposure=None)
    assert result.returncode == 0, result.stderr
    assert "دادهٔ مواجهه نیست" in result.stdout
    product = json.loads(
        (reports / "product_influence_fa.json").read_text(encoding="utf-8")
    )
    assert product["provisional"] is True
    assert product["status"] == "partial"
    assert product["claims"][0]["blocked_by"] == "بدون دادهٔ مواجهه (E2)"
