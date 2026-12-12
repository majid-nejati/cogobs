import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "run_l1.py"


def test_writes_units_instances_and_report(tmp_path):
    source = tmp_path / "docs.jsonl"
    source.write_text(
        json.dumps(
            {
                "id": "d1",
                "lang": "en",
                "body": "First claim. Second claim.",
                "published_at": "2026-01-01",
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    units = tmp_path / "units.jsonl"
    instances = tmp_path / "instances.jsonl"
    report = tmp_path / "l1_ready.json"
    media = tmp_path / "media_map.json"
    media.write_text("{}", encoding="utf-8")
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
            "--input",
            str(source),
            "--media",
            str(media),
            "--units-output",
            str(units),
            "--instances-output",
            str(instances),
            "--report",
            str(report),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    unit_rows = [
        json.loads(line)
        for line in units.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    instance_rows = [
        json.loads(line)
        for line in instances.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert len(unit_rows) == 2
    assert len(instance_rows) == 2
    assert payload["units"] == 2
    assert payload["pass"] is True
    assert payload["media_on"] is True
    assert "2 واحد" in result.stdout
    assert "رسانه=روشن" in result.stdout


def test_media_off_without_flag(tmp_path):
    source = tmp_path / "docs.jsonl"
    source.write_text(
        json.dumps(
            {
                "id": "d1",
                "lang": "en",
                "body": "Only text claim.",
                "published_at": "2026-01-01",
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    units = tmp_path / "units.jsonl"
    instances = tmp_path / "instances.jsonl"
    report = tmp_path / "l1_ready.json"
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
            "--input",
            str(source),
            "--units-output",
            str(units),
            "--instances-output",
            str(instances),
            "--report",
            str(report),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["media_on"] is False
    assert payload["assets"] == 0
    assert "رسانه=خاموش" in result.stdout
