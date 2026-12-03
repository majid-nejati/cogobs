from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LanguageCoverage:
    counts: dict[str, int]
    missing: tuple[str, ...]
    unexpected: tuple[str, ...]


def audit_language_coverage(
    rows: Iterable[Mapping[str, Any]],
    expected_languages: Iterable[str],
) -> LanguageCoverage:
    requested = tuple(expected_languages)
    if not requested or any(
        not isinstance(lang, str) or not lang for lang in requested
    ):
        raise ValueError("expected_languages must contain non-empty language codes")
    expected = tuple(dict.fromkeys(requested))

    counts: Counter[str] = Counter()
    for row_number, row in enumerate(rows, start=1):
        if not isinstance(row, Mapping):
            raise ValueError(f"Row {row_number} must be a mapping")
        lang = row.get("lang")
        if not isinstance(lang, str) or not lang:
            raise ValueError(f"Row {row_number} has no valid lang field")
        counts[lang] += 1

    unexpected = tuple(sorted(set(counts) - set(expected)))
    missing = tuple(lang for lang in expected if counts[lang] == 0)
    return LanguageCoverage(dict(sorted(counts.items())), missing, unexpected)
