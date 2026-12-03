import pytest

from cogobs.frames import read_frames, validate_frame, write_frames
from cogobs.taxonomy.loader import load


def test_write_and_read_frames_round_trip(tmp_path):
    taxonomy = load()
    frames_path = tmp_path / "nested" / "frames.jsonl"

    assert write_frames(frames_path, taxonomy) == 3
    frames = list(read_frames(frames_path))

    assert len(frames) == 3
    assert {frame["lang"] for frame in frames} == {"fa", "ar", "en"}


def test_read_frames_reports_invalid_json_line(tmp_path):
    frames_path = tmp_path / "bad.jsonl"
    frames_path.write_text('{"frame_id":\n', encoding="utf-8")

    with pytest.raises(ValueError, match=r"bad.jsonl:1"):
        list(read_frames(frames_path))


def test_validate_frame_rejects_missing_fields():
    with pytest.raises(ValueError, match="missing required fields"):
        validate_frame({"frame_id": "one"})
