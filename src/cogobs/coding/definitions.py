"""Write taxonomy definitions with positive and sibling negative examples."""
from __future__ import annotations

import csv
from pathlib import Path

from cogobs.taxonomy.loader import LANGUAGES, Taxonomy


def _first_example(examples: list[str], vector: str, lang: str) -> str:
    if not examples:
        raise ValueError(f"Taxonomy vector {vector} has no {lang} exemplar")
    return examples[0]


def near_miss(tax: Taxonomy, vid: str, lang: str) -> str:
    if lang not in LANGUAGES:
        raise ValueError(f"Unsupported language: {lang}")
    vector = tax.get(vid)
    for sibling in sorted(tax.in_family(vector.family), key=lambda item: item.id):
        if sibling.id != vid:
            return _first_example(sibling.exemplars[lang], sibling.id, lang)
    return ""


def write_sheet(
    tax: Taxonomy,
    families: list[str],
    langs: list[str],
    path: str | Path,
) -> int:
    if not families or not langs:
        raise ValueError("families and langs must not be empty")
    if any(not isinstance(family, str) or not family for family in families):
        raise ValueError("families must contain non-empty strings")
    if any(not isinstance(lang, str) or lang not in LANGUAGES for lang in langs):
        raise ValueError("langs may contain only fa, ar, and en")
    if len(set(families)) != len(families):
        raise ValueError("families must not contain duplicates")
    if len(set(langs)) != len(langs):
        raise ValueError("langs must not contain duplicates")
    unknown_families = set(families) - set(tax.families())
    if unknown_families:
        raise ValueError(f"Unknown taxonomy families: {', '.join(sorted(unknown_families))}")

    rows = []
    for family in families:
        for vector in sorted(tax.in_family(family), key=lambda item: item.id):
            for lang in langs:
                rows.append(
                    [
                        vector.id,
                        family,
                        lang,
                        vector.definition,
                        _first_example(vector.exemplars[lang], vector.id, lang),
                        near_miss(tax, vector.id, lang),
                    ]
                )

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", newline="", encoding="utf-8-sig") as output:
        writer = csv.writer(output)
        writer.writerow(
            ["vector", "family", "lang", "definition", "positive", "near_miss"]
        )
        writer.writerows(rows)
    return len(rows)
