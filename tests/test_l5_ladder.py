from cogobs.l5.ladder import gaps, present

D = {"d1": {"snapshot_hash": "x"}, "d2": {"snapshot_hash": "y"}}
T = {
    "operation_id": "o",
    "_docs": {"d1", "d2"},
    "_sources": {"s1", "s2"},
}


def test_e0_e1_present():
    assert present(T, {}, D) == {"E0", "E1"}


def test_no_snapshot_no_e0():
    assert present({**T, "_docs": {"dz"}}, {}, D) == {"E1"}


def test_single_source_no_e1():
    assert "E1" not in present({**T, "_sources": {"s1"}}, {}, D)


def test_exposure_gives_e2():
    assert "E2" in present(T, {"o": {"reach": 3}}, D)


def test_next_is_e2():
    assert gaps(T, {}, D)["next"] == "E2"


def test_blocked_products_named():
    assert "influence" in gaps(T, {}, D)["blocked_products"]


def test_complete_when_e2():
    assert gaps(T, {"o": {"reach": 3}}, D)["next"] is None
