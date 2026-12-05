import pytest

from cogobs.coding.registry import missing, read, write_template


def test_template_rows(tmp_path):
    path = tmp_path / "c.csv"
    assert write_template(["fa", "ar"], str(path)) == 6


def test_missing_counts(tmp_path):
    path = tmp_path / "c.csv"
    write_template(["fa"], str(path))
    assert missing(["fa"], read(str(path))) == {"fa": 3}


def test_filled_reduces_missing(tmp_path):
    path = tmp_path / "c.csv"
    path.write_text(
        "lang,slot,coder_id\nfa,1,k1\nfa,2,\nfa,3,\n",
        encoding="utf-8",
    )
    assert missing(["fa"], read(str(path)))["fa"] == 2


def test_blank_ignored(tmp_path):
    path = tmp_path / "c.csv"
    path.write_text("lang,slot,coder_id\nfa,1,  \n", encoding="utf-8")
    assert read(str(path)).get("fa", []) == []


def test_duplicate_slots_are_rejected(tmp_path):
    path = tmp_path / "c.csv"
    path.write_text(
        "lang,slot,coder_id\nfa,1,k1\nfa,1,k2\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicates slot"):
        read(path)


def test_template_refuses_overwrite_and_missing_rejects_over_capacity(tmp_path):
    path = tmp_path / "c.csv"
    write_template(["fa"], path)

    with pytest.raises(FileExistsError):
        write_template(["fa"], path)
    with pytest.raises(ValueError, match="more than 3"):
        missing(["fa"], {"fa": ["k1", "k2", "k3", "k4"]})
