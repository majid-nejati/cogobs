import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from tools.report_pack import build_report

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _setup_pack(tmp_path, returned_items, coders, calib_passed=()):
    pack_dir = tmp_path / "pack"
    returns_dir = pack_dir / "returns"
    returns_dir.mkdir(parents=True)
    _write_csv(
        pack_dir / "items.csv",
        ["item_id", "round", "lang", "family", "text"],
        [
            {
                "item_id": f"i{index}",
                "round": "main",
                "lang": "fa",
                "family": "V5",
                "text": "متن",
            }
            for index in range(10)
        ],
    )
    _write_csv(
        returns_dir / "r.csv",
        ["item_id", "coder_id", "vectors", "confidence", "seconds"],
        [
            {
                "item_id": item,
                "coder_id": coder,
                "vectors": "V5.1",
                "confidence": "0.8",
                "seconds": "60",
            }
            for item in returned_items
            for coder in coders
        ],
    )
    passed_path = tmp_path / "data" / "calib_passed.json"
    passed_path.parent.mkdir()
    passed_path.write_text(json.dumps(list(calib_passed)), encoding="utf-8")
    return pack_dir, returns_dir, passed_path


def _run_report(tmp_path, pack_dir, returns_dir, passed_path):
    output_path = tmp_path / "reports" / "pack_status.json"
    env = os.environ.copy()
    source_path = str(REPO_ROOT / "src")
    env["PYTHONPATH"] = os.pathsep.join(
        part for part in (source_path, env.get("PYTHONPATH", "")) if part
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "tools" / "report_pack.py"),
            "--items",
            str(pack_dir / "items.csv"),
            "--returns",
            str(returns_dir),
            "--passed",
            str(passed_path),
            "--registry",
            str(pack_dir / "coders.csv"),
            "--output",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=REPO_ROOT,
        env=env,
    ), output_path


def test_report_counts_blank_responses_and_keeps_completion_per_cell(tmp_path):
    items_path = tmp_path / "items.csv"
    _write_csv(
        items_path,
        ["item_id", "family", "lang"],
        [
            {"item_id": "v1-a", "family": "V1", "lang": "en"},
            {"item_id": "v1-b", "family": "V1", "lang": "en"},
            {"item_id": "v2-a", "family": "V2", "lang": "en"},
        ],
    )
    returns_dir = tmp_path / "returns"
    returns_dir.mkdir()
    _write_csv(
        returns_dir / "main_a.csv",
        ["item_id", "coder_id", "vectors"],
        [{"item_id": "v1-a", "coder_id": "coder-a", "vectors": ""}],
    )
    _write_csv(
        returns_dir / "main_b.csv",
        ["item_id", "coder_id", "vectors"],
        [{"item_id": "v1-a", "coder_id": "coder-b", "vectors": "V1.1"}],
    )
    passed_path = tmp_path / "passed.json"
    passed_path.write_text("[]\n", encoding="utf-8")
    registry_path = tmp_path / "coders.csv"
    output_path = tmp_path / "reports" / "pack_status.json"

    report = build_report(
        items_path,
        returns_dir,
        passed_path,
        registry_path,
        output_path,
    )

    cells = {row["cell"]: row for row in report["cells"]}
    assert cells["V1|en"]["returned"] == 1
    assert cells["V1|en"]["completion"] == 0.5
    assert cells["V1|en"]["coders"] == 2
    assert cells["V2|en"]["returned"] == 0
    assert cells["V2|en"]["completion"] == 0.0
    assert report["calibration_checked"] is True
    assert report["uncalibrated"] == ["coder-a", "coder-b"]
    assert json.loads(output_path.read_text(encoding="utf-8")) == report


def test_full_pack_passes(tmp_path):
    pack_dir, returns_dir, passed_path = _setup_pack(
        tmp_path, [f"i{index}" for index in range(10)], ["k1", "k2"], ["k1", "k2"]
    )

    result, _ = _run_report(tmp_path, pack_dir, returns_dir, passed_path)

    assert result.returncode == 0


def test_single_coder_flags(tmp_path):
    pack_dir, returns_dir, passed_path = _setup_pack(
        tmp_path, [f"i{index}" for index in range(10)], ["k1"], ["k1"]
    )

    result, output_path = _run_report(tmp_path, pack_dir, returns_dir, passed_path)

    assert result.returncode == 1
    assert "کم‌کدگذار" in output_path.read_text(encoding="utf-8")


def test_low_completion_flags(tmp_path):
    pack_dir, returns_dir, passed_path = _setup_pack(
        tmp_path, ["i0"], ["k1", "k2"], ["k1", "k2"]
    )

    result, _ = _run_report(tmp_path, pack_dir, returns_dir, passed_path)

    assert result.returncode == 1


def test_uncalibrated_coders_are_listed(tmp_path):
    pack_dir, returns_dir, passed_path = _setup_pack(
        tmp_path, [f"i{index}" for index in range(10)], ["k1", "k2"]
    )

    result, output_path = _run_report(tmp_path, pack_dir, returns_dir, passed_path)

    assert result.returncode == 1
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["uncalibrated"] == ["k1", "k2"]
