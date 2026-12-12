from cogobs.l4.lang import dominant

DOCS = {
    "a": {"lang": "fa"},
    "b": {"lang": "fa"},
    "c": {"lang": "en"},
    "d": {"lang": "ar"},
}


def test_dominant_language():
    assert dominant({"a", "b", "c"}, DOCS) == ("fa", False)


def test_mixed_tie_is_flagged():
    lang, mixed = dominant({"a", "c"}, DOCS)
    assert mixed is True
    assert lang in {"fa", "en"}


def test_missing_docs_return_none():
    assert dominant(set(), DOCS) == (None, False)
    assert dominant({"missing"}, DOCS) == (None, False)
