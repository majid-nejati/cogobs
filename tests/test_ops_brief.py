import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "ops_brief.py"


def _run(tmp_path: Path, *, reports, gates, coders_csv):
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    for name, payload in reports.items():
        (reports_dir / name).write_text(
            json.dumps(payload, ensure_ascii=False),
            encoding="utf-8",
        )
    gates_path = tmp_path / "gates.json"
    gates_path.write_text(json.dumps(gates), encoding="utf-8")
    coders_path = tmp_path / "coders.csv"
    coders_path.write_text(coders_csv, encoding="utf-8-sig")
    brief_json = tmp_path / "brief.json"
    brief_md = tmp_path / "brief.md"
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
            "--reports",
            str(reports_dir),
            "--gates",
            str(gates_path),
            "--coders",
            str(coders_path),
            "--brief-json",
            str(brief_json),
            "--brief-md",
            str(brief_md),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return result, brief_json, brief_md


def test_points_to_backend_when_not_real(tmp_path):
    result, brief_json, brief_md = _run(
        tmp_path,
        reports={"run_summary.json": {"backend_real": False}},
        gates={},
        coders_csv="lang,slot,coder_id\n",
    )
    assert result.returncode == 1
    payload = json.loads(brief_json.read_text(encoding="utf-8"))
    assert payload["next_action"] == "backend"
    assert "بک‌اند" in brief_md.read_text(encoding="utf-8")


def test_all_green_returns_none(tmp_path):
    result, brief_json, _ = _run(
        tmp_path,
        reports={
            "run_summary.json": {"backend_real": True},
            "e_chain.json": {"complete_e2": 2, "by_next": {}},
            "product_map_fa.json": {"status": "published"},
            "backend_doctor.json": {"p95_ms": 12},
        },
        gates={"V1|fa": {"state": "open"}},
        coders_csv=(
            "lang,slot,coder_id\n"
            "fa,1,c1\n"
            "fa,2,c2\n"
        ),
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(brief_json.read_text(encoding="utf-8"))
    assert payload["next_action"] == "none"
    assert payload["published"] == 1
    assert payload["coders"] == 2
