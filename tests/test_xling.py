import pytest

from cogobs.xling.audit import audit_language_coverage


def test_language_audit_reports_counts_missing_and_unexpected():
    result = audit_language_coverage(
        [{"lang": "fa"}, {"lang": "fa"}, {"lang": "en"}, {"lang": "fr"}],
        ["fa", "ar", "en"],
    )

    assert result.counts == {"en": 1, "fa": 2, "fr": 1}
    assert result.missing == ("ar",)
    assert result.unexpected == ("fr",)


def test_language_audit_rejects_rows_without_language():
    with pytest.raises(ValueError, match="Row 1"):
        audit_language_coverage([{}], ["fa"])
