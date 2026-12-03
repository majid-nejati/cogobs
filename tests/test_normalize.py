import pytest

from cogobs.normalize import display, search


def test_persian_search_normalizes_arabic_letters_digits_and_zwnj():
    assert search("fa", "كِتاب‌ها ۱۲") == "کتاب ها 12"


def test_english_display_normalizes_quotes_and_dashes():
    assert display("en", "“Hello”—world") == '"Hello"-world'


def test_unknown_language_is_rejected():
    with pytest.raises(ValueError, match="زبان پشتیبانی نمی‌شود"):
        search("fr", "bonjour")
