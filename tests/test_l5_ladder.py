from cogobs.l5.ladder import gaps, present


def trap(*, docs=None, sources=None, op="op1"):
    return {
        "operation_id": op,
        "_docs": list(docs or []),
        "_sources": list(sources or []),
    }


def test_present_e0_requires_snapshot_hashes():
    docs = {"d1": {"snapshot_hash": "abc"}, "d2": {}}
    assert "E0" not in present(trap(docs=["d1", "d2"]), {}, docs)
    docs["d2"]["snapshot_hash"] = "def"
    assert "E0" in present(trap(docs=["d1", "d2"]), {}, docs)


def test_present_e1_and_e2():
    have = present(
        trap(sources=["a", "b"]),
        {"op1": {"reach": 2}},
        {},
    )
    assert have == {"E1", "E2"}


def test_gaps_lists_next_and_blocked_products():
    report = gaps(trap(sources=["a", "b"]), {}, {})
    assert report["have"] == ["E1"]
    assert report["next"] == "E0"
    assert "influence" in report["blocked_products"]
    assert "protection" in report["blocked_products"]
    assert "map" not in report["blocked_products"]


def test_gaps_clears_when_ladder_complete_through_e3_window():
    report = gaps(
        trap(docs=["d1"], sources=["a", "b"]),
        {"op1": {"reach": 1}},
        {"d1": {"snapshot_hash": "x"}},
    )
    assert report["have"] == ["E0", "E1", "E2"]
    assert report["next"] == "E3"
    assert report["blocked_products"] == ["protection"]
