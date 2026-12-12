from cogobs.l4.lang import dominant, present

D = {
    "a": {"lang": "fa"},
    "b": {"lang": "fa"},
    "c": {"lang": "ar"},
    "d": {"lang": "ar"},
}


def test_majority_wins():
    assert dominant({"a", "b", "c"}, D) == ("fa", False)


def test_tie_is_mixed():
    assert dominant({"a", "c"}, D) == ("fa", True)


def test_empty_is_none():
    assert dominant(set(), D) == (None, False)


def test_unknown_docs_ignored():
    assert dominant({"zz", "a"}, D) == ("fa", False)


def test_present_collects_languages():
    assert present({"a", "c", "zz"}, D) == {"fa", "ar"}
    assert present(set(), D) == set()


def test_present_collects_all():
    docs = {"a": {"lang": "fa"}, "b": {"lang": "ar"}}
    assert present({"a", "b"}, docs) == {"fa", "ar"}


def test_present_ignores_unknown():
    docs = {"a": {"lang": "fa"}}
    assert present({"a", "zz"}, docs) == {"fa"}


def test_present_ignores_invalid_lang_values():
    docs = {
        "a": {"lang": "fa"},
        "b": {"lang": ""},
        "c": {"lang": None},
        "d": "not-a-mapping",
        "e": {"lang": 1},
    }
    assert present({"a", "b", "c", "d", "e"}, docs) == {"fa"}
