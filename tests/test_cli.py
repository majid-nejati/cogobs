import csv
import json

import pytest

from cogobs import cli


def test_build_frames_emits_one_frame_per_language(monkeypatch, tmp_path):
    frames_path = tmp_path / "frames.jsonl"
    monkeypatch.setattr(cli, "FRAMES", frames_path)

    assert cli.build_frames() == 3
    frames = [json.loads(line) for line in frames_path.read_text(encoding="utf-8").splitlines()]
    assert {frame["lang"] for frame in frames} == {"fa", "ar", "en"}


def test_human_eval_creates_a_coding_template(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(cli, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(cli, "FRAMES", tmp_path / "data" / "frames.jsonl")

    cli.human_eval()

    with (tmp_path / "data" / "coding_sheet.csv").open(
        encoding="utf-8-sig", newline=""
    ) as source:
        rows = list(csv.DictReader(source))
    report = json.loads((tmp_path / "reports" / "human_eval.json").read_text())
    assert len(rows) == 3
    assert report["status"] == "template_ready"
    assert report["scored"] is False


def test_human_eval_preserves_existing_coding_sheet(monkeypatch, tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    coding_sheet = data_dir / "coding_sheet.csv"
    coding_sheet.write_text("manual annotations", encoding="utf-8")
    frames_path = data_dir / "frames.jsonl"

    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(cli, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(cli, "FRAMES", frames_path)

    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        cli.human_eval()

    assert coding_sheet.read_text(encoding="utf-8") == "manual annotations"
    assert not frames_path.exists()


def test_natural_eval_reports_missing_dataset(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "REPORTS", tmp_path)

    cli.natural_eval()

    report = json.loads((tmp_path / "natural_eval.json").read_text())
    assert report["status"] == "not_configured"
    assert report["mode"] == "natural"
