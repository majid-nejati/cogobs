from cogobs.l2.negatives import KINDS, generate


def test_counts():
    rows = generate(5)
    assert len(rows) == 15


def test_all_empty_vectors():
    assert all(r["vectors"] == [] for r in generate(3))


def test_kinds_valid():
    assert {r["negative_kind"] for r in generate(30)} <= set(KINDS)


def test_deterministic():
    assert generate(4) == generate(4)


def test_all_langs():
    assert {r["lang"] for r in generate(2)} == {"fa", "ar", "en"}
