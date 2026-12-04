import csv
import json

import pytest

from tools.check_calibration import check_calibration, read_returns


def _write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_check_calibration_writes_report_and_passed_coders(tmp_path):
    key_path = tmp_path / "pack" / "calib_key.csv"
    key_path.parent.mkdir()
    _write_csv(
        key_path,
        ["item_id", "lang", "family", "vectors"],
        [
            {"item_id": f"item-{index}", "lang": "en", "family": "V1", "vectors": label}
            for index, label in enumerate(["V1.1", "V1.1", "V1.2", "V1.2"])
        ],
    )
    response_path = tmp_path / "coder.csv"
    _write_csv(
        response_path,
        ["item_id", "coder_id", "vectors", "confidence", "seconds"],
        [
            {
                "item_id": f"item-{index}",
                "coder_id": coder,
                "vectors": answer,
                "confidence": "",
                "seconds": "",
            }
            for coder, answers in (
                ("passer", ["V1.1", "V1.1", "V1.2", "V1.2"]),
                ("reject", ["V1.1", "V1.2", "V1.2", "V1.1"]),
            )
            for index, answer in enumerate(answers)
        ],
    )
    report_path = tmp_path / "reports" / "calibration_check.json"
    passed_path = tmp_path / "data" / "calib_passed.json"

    results, passed = check_calibration(
        key_path, [response_path], report_path, passed_path
    )

    assert results["passer"] == {"alpha": 1.0, "n": 4, "passed": True}
    assert results["reject"]["passed"] is False
    assert passed == ["passer"]
    assert json.loads(report_path.read_text(encoding="utf-8")) == results
    assert json.loads(passed_path.read_text(encoding="utf-8")) == ["passer"]


def test_check_calibration_fails_closed_when_no_coder_passes(tmp_path):
    key_path = tmp_path / "key.csv"
    _write_csv(
        key_path,
        ["item_id", "vectors"],
        [{"item_id": "item-1", "vectors": "V1.1"}],
    )
    response_path = tmp_path / "answers.csv"
    _write_csv(
        response_path,
        ["item_id", "coder_id", "vectors"],
        [{"item_id": "item-1", "coder_id": "coder", "vectors": "V1.1"}],
    )

    results, passed = check_calibration(
        key_path,
        [response_path],
        tmp_path / "report.json",
        tmp_path / "passed.json",
    )

    assert results["coder"]["passed"] is False
    assert passed == []
    assert json.loads((tmp_path / "passed.json").read_text(encoding="utf-8")) == []


def test_read_returns_rejects_non_calibration_items_and_duplicate_responses(
    tmp_path,
):
    path = tmp_path / "answers.csv"
    _write_csv(
        path,
        ["item_id", "coder_id", "vectors"],
        [
            {"item_id": "unknown", "coder_id": "coder", "vectors": "V1.1"},
        ],
    )
    with pytest.raises(ValueError, match="non-calibration item"):
        read_returns([path], {"known": {"V1.1"}})

    _write_csv(
        path,
        ["item_id", "coder_id", "vectors"],
        [
            {"item_id": "known", "coder_id": "coder", "vectors": "V1.1"},
            {"item_id": "known", "coder_id": "coder", "vectors": "V1.1"},
        ],
    )
    with pytest.raises(ValueError, match="duplicates response"):
        read_returns([path], {"known": {"V1.1"}})
