import pytest

from cogobs.l4.evidence import LEVELS, level, meets, rank


def test_level_requires_documents_and_snapshot_hashes():
    docs = {
        "d1": {"snapshot_hash": "abc", "source": "s1"},
        "d2": {"snapshot_hash": "", "source": "s2"},
        "d3": {"source": "s3"},
    }

    assert level(set(), {"s1"}, docs) == "none"
    assert level({"missing"}, {"s1"}, docs) == "none"
    assert level({"d2"}, {"s2"}, docs) == "none"
    assert level({"d3"}, {"s3"}, docs) == "none"


def test_level_is_e0_for_single_source_and_e1_for_two():
    docs = {
        "d1": {"snapshot_hash": "h1", "source": "s1"},
        "d2": {"snapshot_hash": "h2", "source": "s2"},
    }

    assert level({"d1"}, {"s1"}, docs) == "E0"
    assert level({"d1", "d2"}, {"s1", "s2"}, docs) == "E1"


def test_rank_and_meets_order_levels():
    assert [rank(level_name) for level_name in LEVELS] == [0, 1, 2]
    assert meets("E0", "none")
    assert meets("E1", "E0")
    assert not meets("E0", "E1")
    assert meets("E1", "E1")


def test_rank_rejects_unknown_level():
    with pytest.raises(ValueError, match="Unknown evidence level"):
        rank("E2")
