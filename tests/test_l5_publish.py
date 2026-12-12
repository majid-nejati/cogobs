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


def trap(op, langs=("fa",)):
    return {
        "operation_id": op,
        "archetype": {"archetype": "sunk_cost_lock"},
        "evidence": "E1",
        "gate_clean": True,
        "ready_vectors": ["V12.2"],
        "langs": list(langs),
        "ti_raw": 0.5,
    }


def run(tmp_path: Path):
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--traps",
            str(tmp_path / "traps.jsonl"),
            "--l4",
            str(tmp_path / "l4.json"),
            "--cascade",
            str(tmp_path / "cascade.jsonl"),
            "--reports",
            str(tmp_path / "reports"),
            "--langs",
            "fa",
            "ar",
            "en",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def base(tmp_path: Path):
    (tmp_path / "l4.json").write_text("{}", encoding="utf-8")
    w_jsonl(tmp_path / "cascade.jsonl", [{"item_id": "d", "hidden": []}])


def test_all_langs_blocked_exit_one(tmp_path):
    base(tmp_path)
    w_jsonl(tmp_path / "traps.jsonl", [trap("o1")])
    assert run(tmp_path).returncode == 1


def test_one_lang_published_still_exit_zero(tmp_path):
    base(tmp_path)
    w_jsonl(tmp_path / "traps.jsonl", [trap("o1"), trap("o2")])
    assert run(tmp_path).returncode == 0
    index = json.loads(
        (tmp_path / "reports" / "products_index.json").read_text(encoding="utf-8")
    )
    assert {item["lang"] for item in index} == {"fa", "ar", "en"}


def test_missing_lang_blocked(tmp_path):
    base(tmp_path)
    w_jsonl(tmp_path / "traps.jsonl", [trap("o1"), trap("o2")])
    run(tmp_path)
    index = json.loads(
        (tmp_path / "reports" / "products_index.json").read_text(encoding="utf-8")
    )
    assert [
        item["status"] for item in index if item["lang"] == "ar"
    ] == ["blocked"]
