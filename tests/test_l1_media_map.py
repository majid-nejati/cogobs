from cogobs.l1.media import entries


def test_string_becomes_image():
    assert entries({"d": ["a.png"]}) == {
        "d": [{"path": "a.png", "kind": "image"}]
    }


def test_dict_kept():
    assert (
        entries({"d": [{"path": "a.wav", "kind": "audio"}]})["d"][0]["kind"]
        == "audio"
    )


def test_bad_kind_dropped():
    assert entries({"d": [{"path": "x", "kind": "video"}]}) == {}


def test_empty_path_dropped():
    assert entries({"d": [{"path": "", "kind": "image"}]}) == {}


def test_empty_list_dropped():
    assert entries({"d": []}) == {}


def test_mixed_kinds_preserved():
    out = entries({"d": ["a.png", {"path": "b.wav", "kind": "audio"}]})
    assert [e["kind"] for e in out["d"]] == ["image", "audio"]
