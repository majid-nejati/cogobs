from cogobs.l4.evidence import level, meets

D = {
    "a": {"snapshot_hash": "x"},
    "b": {"snapshot_hash": "y"},
    "c": {"snapshot_hash": ""},
}


def test_multi_source_is_e1():
    assert level({"a", "b"}, {"s1", "s2"}, D) == "E1"


def test_single_source_is_e0():
    assert level({"a"}, {"s1"}, D) == "E0"


def test_missing_snapshot_is_none():
    assert level({"c"}, {"s1"}, D) == "none"


def test_empty_is_none():
    assert level(set(), set(), D) == "none"


def test_meets():
    assert meets("E1", "E0") and not meets("E0", "E1")
