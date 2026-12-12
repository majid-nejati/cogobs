import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l4.py"


def w(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".json" and isinstance(rows, dict):
        path.write_text(json.dumps(rows), encoding="utf-8")
        return
    path.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )


def setup(tmp_path: Path, lang="fa", gate_lang="fa"):
    w(
        tmp_path / "data" / "l3_edges.jsonl",
        [{"a": "u1", "b": "u2", "kind": "synergy", "lift": 2.0}],
    )
    w(
        tmp_path / "data" / "l1_instances.jsonl",
        [
            {
                "unit_id": "u1",
                "document_id": "d1",
                "seen_at": "2026-01-01T00:00:00Z",
            },
            {
                "unit_id": "u2",
                "document_id": "d2",
                "seen_at": "2026-01-01T01:00:00Z",
            },
        ],
    )
    w(
        tmp_path / "data" / "documents_synth.jsonl",
        [
            {
                "id": "d1",
                "source": "s1",
                "lang": lang,
                "snapshot_hash": "x",
            },
            {
                "id": "d2",
                "source": "s2",
                "lang": lang,
                "snapshot_hash": "y",
            },
        ],
    )
    w(
        tmp_path / "reports" / "cascade.jsonl",
        [
            {"item_id": "d1", "accepted": ["V5.1"]},
            {"item_id": "d2", "accepted": ["V8.1"]},
        ],
    )
    w(
        tmp_path / "data" / "gates.json",
        {
            f"V5.1|{gate_lang}": {
                "family": "V5",
                "vector": "V5.1",
                "scope": "vector",
                "lang": gate_lang,
                "alpha": 0.9,
                "ci": [0.85, 0.95],
                "support": 40,
            },
            f"V8.1|{gate_lang}": {
                "family": "V8",
                "vector": "V8.1",
                "scope": "vector",
                "lang": gate_lang,
                "alpha": 0.9,
                "ci": [0.85, 0.95],
                "support": 40,
            },
        },
    )
    (tmp_path / "data" / "trap_stages.json").unlink(missing_ok=True)
    config_dir = tmp_path / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "dev.yaml").write_text(
        f"extends: '{(ROOT / 'config' / 'dev.yaml').as_posix()}'\n",
        encoding="utf-8",
    )


def run(tmp_path: Path):
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def trap(tmp_path: Path):
    return json.loads(
        (tmp_path / "data" / "traps.jsonl").read_text(encoding="utf-8").strip()
    )


def test_lang_recorded(tmp_path):
    setup(tmp_path)
    result = run(tmp_path)
    assert result.returncode == 0, result.stderr
    assert trap(tmp_path)["lang"] == "fa"
    assert trap(tmp_path)["mixed_lang"] is False


def test_ready_uses_dominant_lang(tmp_path):
    setup(tmp_path, lang="ar", gate_lang="ar")
    result = run(tmp_path)
    assert result.returncode == 0, result.stderr
    assert trap(tmp_path)["gate_clean"] is True


def test_gate_other_lang_not_clean(tmp_path):
    setup(tmp_path, lang="ar", gate_lang="fa")
    result = run(tmp_path)
    assert result.returncode == 0, result.stderr
    assert trap(tmp_path)["gate_clean"] is False
