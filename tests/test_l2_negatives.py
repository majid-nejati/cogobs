from cogobs.l2.negatives import KINDS, generate


def test_generate_counts_and_langs():
    rows = generate(2, seed=1)
    assert len(rows) == 6
    assert {row["lang"] for row in rows} == {"fa", "ar", "en"}
    assert all(row["synthetic"] is True for row in rows)
    assert all(row["vectors"] == [] for row in rows)
    assert all(row["negative_kind"] in KINDS for row in rows)


def test_generate_is_deterministic():
    assert generate(3, seed=42) == generate(3, seed=42)


def test_generate_sorted_by_published_at():
    stamps = [row["published_at"] for row in generate(5, seed=7)]
    assert stamps == sorted(stamps)
