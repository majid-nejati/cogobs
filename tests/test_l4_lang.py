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
