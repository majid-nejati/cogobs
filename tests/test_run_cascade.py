import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_cascade.py"


def _write_jsonl(path, record):
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")


def test_cli_separates_visible_from_product_ready(tmp_path):
    documents = tmp_path / "documents.jsonl"
    seeds = tmp_path / "seeds.jsonl"
    gates = tmp_path / "gates.json"
    calibration = tmp_path / "calibration.json"
    config = tmp_path / "config.yaml"
    output = tmp_path / "predictions.jsonl"
    summary = tmp_path / "summary.json"
    cache_dir = tmp_path / "cache"
    config.write_text(
        f'extends: "{(ROOT / "config" / "dev.yaml").as_posix()}"\n'
        f'backend:\n  cache_dir: "{cache_dir.as_posix()}"\n',
        encoding="utf-8",
    )
    _write_jsonl(documents, {"id": "d1", "lang": "en", "text": "everyone says"})
    _write_jsonl(
        seeds,
        {"lang": "en", "text": "everyone says", "vector_id": "V8.1"},
    )
    gates.write_text(
        json.dumps(
            {
                "V8|en": {
                    "family": "V8",
                    "lang": "en",
                    "alpha": 0.9,
                    "ci": [0.8, 0.95],
                    "support": 20,
                    "state": "open",
                }
            }
        ),
        encoding="utf-8",
    )
    calibration.write_text(
        json.dumps(
            {"version": 1, "curves": {"V8|en": [[0.0, 0.0], [1.0, 1.0]]}}
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"

    subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--config",
            str(config),
            "--documents",
            str(documents),
            "--seeds",
            str(seeds),
            "--gates",
            str(gates),
            "--calibration",
            str(calibration),
            "--output",
            str(output),
            "--summary",
            str(summary),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )

    record = json.loads(output.read_text(encoding="utf-8").strip())
    assert record["accepted"] == ["V8.1"]
    assert record["vectors"] == []
    assert record["product_ready"] == []
    assert record["codings"][0]["gate_source"] == "inherited"
    assert record["codings"][0]["visible"] is True
    summary_record = json.loads(summary.read_text(encoding="utf-8"))
    assert summary_record["n_docs"] == 1
    assert summary_record["strong"] == 1
    assert summary_record["product_ready"] == 0
    assert summary_record["calibrated_cells"] == 1
    assert summary_record["gate_source_counts"] == {"inherited": 1}
