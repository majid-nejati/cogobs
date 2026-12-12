import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l5_map.py"


def w_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )


def trap(op, ev="E1"):
    return {
        "operation_id": op,
        "archetype": {"archetype": "sunk_cost_lock"},
        "evidence": ev,
        "gate_clean": True,
        "ready_vectors": ["V12.2"],
        "langs": ["fa"],
        "ti_raw": 0.5,
    }


def run(tmp_path: Path):
    traps = tmp_path / "traps.jsonl"
    l4 = tmp_path / "l4.json"
    cascade = tmp_path / "cascade.jsonl"
    output = tmp_path / "product_map.json"
    markdown = tmp_path / "product_map.md"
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
            "--l4",
            str(l4),
            "--cascade",
            str(cascade),
            "--output",
            str(output),
            "--markdown",
            str(markdown),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return result, markdown


def test_blocked_exit_one(tmp_path):
    w_jsonl(tmp_path / "traps.jsonl", [trap("o1")])
    (tmp_path / "l4.json").write_text("{}", encoding="utf-8")
    w_jsonl(tmp_path / "cascade.jsonl", [{"item_id": "d", "hidden": []}])
    result, _ = run(tmp_path)
    assert result.returncode == 1


def test_published_writes_markdown(tmp_path):
    w_jsonl(tmp_path / "traps.jsonl", [trap("o1"), trap("o2")])
    (tmp_path / "l4.json").write_text("{}", encoding="utf-8")
    w_jsonl(tmp_path / "cascade.jsonl", [{"item_id": "d", "hidden": []}])
    result, markdown = run(tmp_path)
    assert result.returncode == 0
    assert "فرضیهٔ تحلیلی" in markdown.read_text(encoding="utf-8")
