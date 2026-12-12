import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l4.py"


def w(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(rows, dict):
        path.write_text(json.dumps(rows), encoding="utf-8")
        return
    path.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )


def setup(tmp_path: Path, lang="fa", gate_lang="fa"):
    edges = tmp_path / "edges.json"
    cascade = tmp_path / "cascade.jsonl"
    documents = tmp_path / "documents.jsonl"
    gates = tmp_path / "gates.json"
    traps = tmp_path / "traps.jsonl"
    report = tmp_path / "l4.json"
    state = tmp_path / "trap_stages.json"
    history = tmp_path / "traps_history.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    config = tmp_path / "dev.yaml"

    edges.write_text(
        json.dumps([{"source": "V5.1", "target": "V8.1", "lift": 2.0}]),
        encoding="utf-8",
    )
    w(
        cascade,
        [
            {
                "id": "u1",
                "doc_id": "d1",
                "timestamp": "2026-01-01T00:00:00Z",
                "accepted": ["V5.1", "V8.1"],
            },
            {
                "id": "u2",
                "doc_id": "d2",
                "timestamp": "2026-01-01T01:00:00Z",
                "accepted": ["V5.1", "V8.1"],
            },
        ],
    )
    w(
        documents,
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
        gates,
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
    config.write_text(
        f"extends: '{(ROOT / 'config' / 'dev.yaml').as_posix()}'\n",
        encoding="utf-8",
    )
    return {
        "edges": edges,
        "cascade": cascade,
        "documents": documents,
        "gates": gates,
        "traps": traps,
        "report": report,
        "state": state,
        "history": history,
        "ledger": ledger,
        "config": config,
    }


def run(paths):
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--edges",
            str(paths["edges"]),
            "--cascade",
            str(paths["cascade"]),
            "--documents",
            str(paths["documents"]),
            "--gates",
            str(paths["gates"]),
            "--output",
            str(paths["traps"]),
            "--report",
            str(paths["report"]),
            "--state",
            str(paths["state"]),
            "--history",
            str(paths["history"]),
            "--ledger",
            str(paths["ledger"]),
            "--config",
            str(paths["config"]),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def trap(paths):
    return json.loads(paths["traps"].read_text(encoding="utf-8").strip())


def setup_multi(tmp_path: Path, langs=("fa", "ar"), gate=("fa", "ar")):
    paths = setup(tmp_path, lang=langs[0], gate_lang=langs[0])
    w(
        paths["documents"],
        [
            {
                "id": "d1",
                "source": "s1",
                "lang": langs[0],
                "snapshot_hash": "x",
            },
            {
                "id": "d2",
                "source": "s2",
                "lang": langs[1],
                "snapshot_hash": "y",
            },
        ],
    )
    gates = {}
    for language in gate:
        gates[f"V5.1|{language}"] = {
            "family": "V5",
            "vector": "V5.1",
            "scope": "vector",
            "lang": language,
            "alpha": 0.9,
            "ci": [0.85, 0.95],
            "support": 40,
        }
        gates[f"V8.1|{language}"] = {
            "family": "V8",
            "vector": "V8.1",
            "scope": "vector",
            "lang": language,
            "alpha": 0.9,
            "ci": [0.85, 0.95],
            "support": 40,
        }
    w(paths["gates"], gates)
    return paths


def test_lang_recorded(tmp_path):
    paths = setup(tmp_path)
    result = run(paths)
    assert result.returncode == 0, result.stderr
    recorded = trap(paths)
    assert recorded["lang"] == "fa"
    assert recorded["langs"] == ["fa"]
    assert recorded["mixed_lang"] is False


def test_multi_lang_requires_both_gates(tmp_path):
    paths = setup_multi(tmp_path, langs=("fa", "ar"), gate=("fa",))
    result = run(paths)
    assert result.returncode == 0, result.stderr
    recorded = trap(paths)
    assert recorded["gate_clean"] is False
    assert recorded["langs"] == ["ar", "fa"]


def test_multi_lang_clean_when_both_open(tmp_path):
    paths = setup_multi(tmp_path, langs=("fa", "ar"), gate=("fa", "ar"))
    result = run(paths)
    assert result.returncode == 0, result.stderr
    assert trap(paths)["gate_clean"] is True


def test_single_lang_still_works(tmp_path):
    paths = setup(tmp_path)
    result = run(paths)
    assert result.returncode == 0, result.stderr
    recorded = trap(paths)
    assert recorded["gate_clean"] is True
    assert recorded["langs"] == ["fa"]
