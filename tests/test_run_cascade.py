import json
import os
import subprocess
import sys
from pathlib import Path

from cogobs.config import load as load_config
from cogobs.l2.fingerprint import compute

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
        json.dumps({"V8|en": [[0.0, 0.0], [1.0, 1.0]]}),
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


def test_cli_accepts_multiple_document_files(tmp_path):
    docs_a = tmp_path / "a.jsonl"
    docs_b = tmp_path / "b.jsonl"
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
    _write_jsonl(docs_a, {"id": "d1", "lang": "en", "text": "everyone says"})
    _write_jsonl(docs_b, {"id": "d2", "lang": "en", "text": "everyone says"})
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
        json.dumps({"V8|en": [[0.0, 0.0], [1.0, 1.0]]}),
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
            str(docs_a),
            str(docs_b),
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

    records = [
        json.loads(line)
        for line in output.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert [row["id"] for row in records] == ["d1", "d2"]
    assert json.loads(summary.read_text(encoding="utf-8"))["n_docs"] == 2


def test_unavailable_backend_exits_before_running_cascade(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text(
        f'extends: "{(ROOT / "config" / "dev.yaml").as_posix()}"\n'
        "backend:\n"
        "  embedder: http\n"
        '  health_url: "http://127.0.0.1:9/health"\n',
        encoding="utf-8",
    )
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--config",
            str(config),
            "--documents",
            str(tmp_path / "documents.jsonl"),
            "--seeds",
            str(tmp_path / "seeds.jsonl"),
            "--output",
            str(tmp_path / "predictions.jsonl"),
        ],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )

    assert result.returncode == 1
    assert "بک‌اند آماده نیست:" in result.stderr


def _write_stale_fingerprint(tmp_path, config_path):
    config = load_config(config_path)
    fingerprint = compute(config, "old-embed-model", "old-llm-model")
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    (data / "backend_fingerprint.json").write_text(
        json.dumps(
            {
                "fingerprint": fingerprint,
                "embed_model": "old-embed-model",
                "llm_model": "old-llm-model",
                "at": "2026-01-01T00:00:00+00:00",
            }
        ),
        encoding="utf-8",
    )


def _fingerprint_cli(tmp_path, config, allow_model_change=False):
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing_pythonpath if existing_pythonpath else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    args = [
        sys.executable,
        str(SCRIPT),
        "--config",
        str(config),
        "--documents",
        str(tmp_path / "documents.jsonl"),
        "--seeds",
        str(tmp_path / "seeds.jsonl"),
        "--output",
        str(tmp_path / "predictions.jsonl"),
    ]
    if allow_model_change:
        args.append("--allow-model-change")
    return subprocess.run(
        args,
        cwd=tmp_path,
        env=env,
        check=False,
        capture_output=True,
        encoding="utf-8",
        text=True,
    )


def _fingerprint_config(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text(
        f'extends: "{(ROOT / "config" / "dev.yaml").as_posix()}"\n'
        "backend:\n"
        "  embed_model_id: embed-v2\n"
        "  llm_model_id: llm-v2\n",
        encoding="utf-8",
    )
    return config


def test_stale_backend_fingerprint_blocks_cascade(tmp_path):
    config = _fingerprint_config(tmp_path)
    _write_stale_fingerprint(tmp_path, config)

    result = _fingerprint_cli(tmp_path, config)

    assert result.returncode == 1
    assert "پیکرهٔ بذر کهنه است" in result.stderr
    assert "make fit_calibration" in result.stderr


def test_allow_model_change_bypasses_fingerprint_guard(tmp_path):
    config = _fingerprint_config(tmp_path)
    _write_stale_fingerprint(tmp_path, config)
    (tmp_path / "seeds.jsonl").write_text("", encoding="utf-8")

    result = _fingerprint_cli(tmp_path, config, allow_model_change=True)

    assert result.returncode == 1
    assert "پیکرهٔ بذر کهنه است" not in result.stderr
    assert "Seed file contains no usable examples" in result.stderr
