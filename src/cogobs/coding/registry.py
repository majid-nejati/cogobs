"""Registry of coder assignments by language and slot."""
from __future__ import annotations

import csv
from collections.abc import Mapping
from pathlib import Path

from cogobs.taxonomy.loader import LANGUAGES

SLOTS_PER_LANG = 3


def _validate_languages(langs: list[str]) -> None:
    if not langs:
        raise ValueError("langs must not be empty")
    if any(not isinstance(lang, str) or lang not in LANGUAGES for lang in langs):
        raise ValueError("langs may contain only fa, ar, and en")
    if len(set(langs)) != len(langs):
        raise ValueError("langs must not contain duplicates")


def _validate_slot_count(slots_per_lang: int) -> None:
    if type(slots_per_lang) is not int or slots_per_lang < 1:
        raise ValueError("slots_per_lang must be a positive integer")


def write_template(
    langs: list[str],
    path: str | Path,
    slots_per_lang: int = SLOTS_PER_LANG,
) -> int:
    _validate_languages(langs)
    _validate_slot_count(slots_per_lang)

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with destination.open("x", newline="", encoding="utf-8-sig") as output:
        writer = csv.writer(output)
        writer.writerow(["lang", "slot", "coder_id"])
        for lang in langs:
            for slot in range(1, slots_per_lang + 1):
                writer.writerow([lang, slot, ""])
                count += 1
    return count


def read(
    path: str | Path,
    slots_per_lang: int = SLOTS_PER_LANG,
) -> dict[str, list[str]]:
    _validate_slot_count(slots_per_lang)
    registry: dict[str, list[str]] = {}
    seen_slots: set[tuple[str, int]] = set()

    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"lang", "slot", "coder_id"}
        if reader.fieldnames is None:
            raise ValueError(f"{path} is missing a CSV header")
        missing_columns = required - set(reader.fieldnames)
        if missing_columns:
            raise ValueError(
                f"{path} is missing columns: {', '.join(sorted(missing_columns))}"
            )

        for row_number, row in enumerate(reader, start=2):
            lang_value = row.get("lang")
            slot_value = row.get("slot")
            coder_value = row.get("coder_id")
            if lang_value is None or not lang_value.strip():
                raise ValueError(f"{path}:{row_number} has an empty lang")
            lang = lang_value.strip()
            if lang not in LANGUAGES:
                raise ValueError(f"{path}:{row_number} has unsupported language {lang}")
            if slot_value is None:
                raise ValueError(f"{path}:{row_number} is missing slot")
            try:
                slot = int(slot_value.strip())
            except ValueError as error:
                raise ValueError(f"{path}:{row_number} has an invalid slot") from error
            if not 1 <= slot <= slots_per_lang:
                raise ValueError(
                    f"{path}:{row_number} slot must be between 1 and {slots_per_lang}"
                )
            slot_key = (lang, slot)
            if slot_key in seen_slots:
                raise ValueError(f"{path}:{row_number} duplicates slot {slot} for {lang}")
            seen_slots.add(slot_key)

            coder_id = (coder_value or "").strip()
            if not coder_id:
                continue
            assigned = registry.setdefault(lang, [])
            if coder_id in assigned:
                raise ValueError(
                    f"{path}:{row_number} duplicates coder {coder_id} for {lang}"
                )
            assigned.append(coder_id)

    return registry


def missing(
    langs: list[str],
    reg: Mapping[str, list[str]],
    slots_per_lang: int = SLOTS_PER_LANG,
) -> dict[str, int]:
    _validate_languages(langs)
    _validate_slot_count(slots_per_lang)
    if not isinstance(reg, Mapping):
        raise TypeError("reg must be a mapping of languages to coder IDs")

    result: dict[str, int] = {}
    for lang in langs:
        coders = reg.get(lang, [])
        if not isinstance(coders, list):
            raise TypeError(f"Registry entries for {lang} must be a list")
        if any(not isinstance(coder, str) or not coder.strip() for coder in coders):
            raise ValueError(f"Registry entries for {lang} must be non-empty strings")
        if len(set(coders)) != len(coders):
            raise ValueError(f"Registry contains duplicate coder IDs for {lang}")
        if len(coders) > slots_per_lang:
            raise ValueError(f"Registry has more than {slots_per_lang} coders for {lang}")
        result[lang] = slots_per_lang - len(coders)
    return result
