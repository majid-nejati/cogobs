from cogobs.l1.image.templates import Library


def test_exact_match_returns_template():
    library = Library(threshold=8)
    library.add(0xABCD1234DEADBEEF, "t1", "banner")
    result = library.match(0xABCD1234DEADBEEF)
    assert result == {
        "template_id": "t1",
        "distance": 0,
        "label": "banner",
    }


def test_far_hash_is_unmatched():
    library = Library(threshold=2)
    library.add(0x0, "t1", "blank")
    result = library.match(0xFFFFFFFFFFFFFFFF)
    assert result["template_id"] is None
    assert result["distance"] is None


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "templates.json"
    library = Library(threshold=5)
    library.add(42, "t1", "mark")
    library.save(path)
    restored = Library.load(path)
    assert restored.threshold == 5
    assert restored.match(42)["template_id"] == "t1"
    assert restored.match(42)["label"] == "mark"


def test_load_missing_file_is_empty(tmp_path):
    library = Library.load(tmp_path / "missing.json")
    assert library.labels == {}
    assert library.match(1)["template_id"] is None
