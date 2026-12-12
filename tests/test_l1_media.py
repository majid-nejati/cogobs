from cogobs.l1.media import entries


def test_string_is_image_for_back_compat():
    assert entries({"d1": ["a.png"]}) == {
        "d1": [{"path": "a.png", "kind": "image"}]
    }


def test_dict_entries_keep_kind():
    assert entries(
        {
            "d1": [
                {"path": "a.png", "kind": "image"},
                {"path": "b.wav", "kind": "audio"},
            ]
        }
    ) == {
        "d1": [
            {"path": "a.png", "kind": "image"},
            {"path": "b.wav", "kind": "audio"},
        ]
    }


def test_skips_invalid_items():
    assert entries(
        {
            "d1": [
                {"path": "x", "kind": "video"},
                {"kind": "image"},
                12,
            ]
        }
    ) == {}
