import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l5_map.py"


def _write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def _trap(operation_id, archetype, *, evidence="E1", langs=None):
    return {
        "operation_id": operation_id,
        "archetype": {"archetype": archetype, "score": 0.5},
        "evidence": evidence,
        "gate_clean": True,
        "ready_vectors": ["V5.1", "V8.1"],
        "langs": langs if langs is not None else ["fa"],
    }


def _run(tmp_path: Path, traps, langs=("fa",)):
    traps_path = tmp_path / "traps.jsonl"
    l4_path = tmp_path / "l4.json"
    cascade_path = tmp_path / "cascade.jsonl"
    reports = tmp_path / "reports"
    _write_jsonl(traps_path, traps)
    l4_path.write_text(
        json.dumps({"run_id": "run-1", "gate_clean": 2, "evidence": {"E1": 2}}),
        encoding="utf-8",
    )
    _write_jsonl(cascade_path, [{"hidden": []}])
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
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return result, reports


def test_publishes_when_claims_meet_evidence(tmp_path):
    result, reports = _run(
        tmp_path,
        [
            _trap("op1", "victimhood_consensus"),
            _trap("op2", "victimhood_consensus"),
        ],
    )
    assert result.returncode == 0, result.stderr
    product = json.loads(
        (reports / "product_map_fa.json").read_text(encoding="utf-8")
    )
    assert product["status"] == "published"
    assert product["langs"] == ["fa"]
    assert "نقشهٔ شناختی" in (reports / "product_map_fa.md").read_text(
        encoding="utf-8"
    )
    index = json.loads((reports / "products_index.json").read_text(encoding="utf-8"))
    assert index == [
        {
            "lang": "fa",
            "status": "published",
            "claims": 1,
            "stopped_at": None,
        }
    ]


def test_blocks_language_without_eligible_claims(tmp_path):
    result, reports = _run(
        tmp_path,
        [_trap("op1", "victimhood_consensus")],
        langs=("fa", "ar"),
    )
    assert result.returncode == 1
    assert "fa: blocked" in result.stdout
    assert "ar: blocked" in result.stdout
    assert json.loads(
        (reports / "product_map_fa.json").read_text(encoding="utf-8")
    )["status"] == "blocked"
