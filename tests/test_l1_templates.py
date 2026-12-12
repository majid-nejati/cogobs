from cogobs.l1.image.templates import Library


def test_match_within_threshold():
    library = Library()
    # Same lower 16-bit band, one bit flipped higher — visible to banded lookup.
    library.add(0x0000_00F0, "t1", "slogan")
    assert library.match(0x0001_00F0)["template_id"] == "t1"


def test_no_match_far():
    library = Library()
    library.add(0b1111_0000_1111_0000, "t1")
    assert library.match(0b0000_1111_0000_1111)["template_id"] is None


def test_roundtrip(tmp_path):
    library = Library()
    library.add(0b1010, "t1", "x")
    path = tmp_path / "t.json"
    library.save(path)
    assert Library.load(path).labels["t1"] == "x"
