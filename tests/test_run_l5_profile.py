import json
import os
import subprocess
import sys
from pathlib import Path

from cogobs.l5.process import REVIEWED
from cogobs.l5.uncertainty import MIN_N

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l5_profile.py"


def _write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def _trap(operation_id, *, vectors=None, evidence="E1", langs=None):
    return {
        "operation_id": operation_id,
        "ready_vectors": vectors or ["V12.2"],
        "gate_clean": True,
        "langs": langs if langs is not None else ["fa"],
        "evidence": evidence,
    }


def _run(tmp_path: Path, traps, cascade_rows, langs=("fa",), u_min=0.5):
    traps_path = tmp_path / "traps.jsonl"
    l4_path = tmp_path / "l4.json"
    cascade_path = tmp_path / "cascade.jsonl"
    reports = tmp_path / "reports"
    _write_jsonl(traps_path, traps)
    l4_path.write_text(
        json.dumps({"run_id": "run-1"}),
        encoding="utf-8",
    )
    _write_jsonl(cascade_path, cascade_rows)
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
            "--reports",
            str(reports),
            "--langs",
            *langs,
            "--u-min",
            str(u_min),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return result, reports


def test_publishes_when_vector_clears_uncertainty(tmp_path):
    accepted = ["V12.2"] * MIN_N + ["V5.1"] * MIN_N
    result, reports = _run(
        tmp_path,
        [_trap("op1")],
        [{"hidden": [], "accepted": accepted}],
    )
    assert result.returncode == 0, result.stderr
    index = json.loads(result.stdout)
    assert index[0]["status"] == "published"
    assert index[0]["claims"] == 1
    product = json.loads(
        (reports / "product_profile_fa.json").read_text(encoding="utf-8")
    )
    assert product["kind"] == "profile"
    assert product["status"] == "published"
    assert product["claims"][0]["vectors"] == ["V12.2"]
    assert product["provisional"] is (not REVIEWED.exists())
    assert "u_map" in product["provenance"]


def test_exits_blocked_when_no_claims(tmp_path):
    result, reports = _run(
        tmp_path,
        [_trap("op1")],
        [{"hidden": [], "accepted": ["V12.2"] * 3}],
    )
    assert result.returncode == 1
    product = json.loads(
        (reports / "product_profile_fa.json").read_text(encoding="utf-8")
    )
    assert product["status"] == "blocked"
