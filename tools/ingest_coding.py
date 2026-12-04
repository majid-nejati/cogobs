"""Validate, filter, and merge main-round coder sheets."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from cogobs.coding.stats import active, per_coder
from cogobs.taxonomy.loader import LANGUAGES, Taxonomy
from cogobs.taxonomy.loader import load as load_taxonomy

MAX_VECTORS_PER_ITEM = 3


def _read_csv(path: Path, required: set[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError(f"{path} is missing a CSV header")
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")
        return list(reader)


def _cell(row: dict[str, str], field: str, source: str) -> str:
    value = row[field]
    if value is None or not value.strip():
        raise ValueError(f"{source} has an empty {field}")
    return value.strip()


def _load_items(
    path: Path,
) -> tuple[dict[str, str], dict[str, str]]:
    languages: dict[str, str] = {}
    families: dict[str, str] = {}
    for row_number, row in enumerate(
        _read_csv(path, {"item_id", "lang", "family", "round"}), start=2
    ):
        source = f"{path}:{row_number}"
        item = _cell(row, "item_id", source)
        if item in languages:
            raise ValueError(f"{source} duplicates item_id {item}")
        if row["round"] != "main":
            continue
        language = _cell(row, "lang", source)
        if language not in LANGUAGES:
            raise ValueError(f"{source} has unsupported lang {language}")
        languages[item] = language
        families[item] = _cell(row, "family", source)
    if not languages:
        raise ValueError(f"{path} contains no main-round items")
    return languages, families


def _load_passed(path: Path) -> set[str]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path} contains invalid JSON") from error
    if not isinstance(value, list) or any(
        not isinstance(coder, str) or not coder.strip() for coder in value
    ):
        raise ValueError(f"{path} must contain a JSON array of coder IDs")
    if len(set(value)) != len(value):
        raise ValueError(f"{path} contains duplicate coder IDs")
    return set(value)


def ingest(
    sheet_paths: list[Path],
    items_path: Path,
    passed_path: Path,
    taxonomy: Taxonomy,
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, dict[str, set[str]]],
    list[str],
    list[str],
]:
    lang_by_item, family_by_item = _load_items(items_path)
    passed = _load_passed(passed_path)
    valid_vectors = {
        vector.id for family in taxonomy.families() for vector in taxonomy.in_family(family)
    }

    sheets: dict[str, dict[str, set[str]]] = defaultdict(dict)
    errors: list[str] = []
    skipped: set[str] = set()
    for path in sheet_paths:
        for row_number, row in enumerate(
            _read_csv(path, {"item_id", "coder_id", "vectors"}), start=2
        ):
            coder = (row["coder_id"] or "").strip()
            if not coder:
                continue
            if coder not in passed:
                skipped.add(coder)
                continue

            source = f"{path}:{row_number}"
            try:
                item = _cell(row, "item_id", source)
            except ValueError as error:
                errors.append(str(error))
                continue
            if item not in lang_by_item:
                errors.append(f"{source} is not a known main-round item: {item}")
                continue
            if item in sheets[coder]:
                errors.append(f"{source} duplicates response for coder {coder}, item {item}")
                continue

            value = row["vectors"]
            if value is None:
                errors.append(f"{source} is missing vectors")
                continue
            vectors = {vector.strip() for vector in value.split(";") if vector.strip()}
            bad = vectors - valid_vectors
            if bad:
                errors.append(f"{source} has unknown vectors: {', '.join(sorted(bad))}")
                vectors -= bad
            wrong_family = {
                vector
                for vector in vectors
                if taxonomy.get(vector).family != family_by_item[item]
            }
            if wrong_family:
                errors.append(
                    f"{source} has vectors outside family {family_by_item[item]}: "
                    f"{', '.join(sorted(wrong_family))}"
                )
                vectors -= wrong_family
            if len(vectors) > MAX_VECTORS_PER_ITEM:
                errors.append(
                    f"{source} has more than {MAX_VECTORS_PER_ITEM} vectors"
                )
                continue
            sheets[coder][item] = vectors

    stats = per_coder(sheets)
    return stats, active(sheets, stats), errors, sorted(skipped)


def _write_outputs(
    stats: dict[str, dict[str, Any]],
    keep: dict[str, dict[str, set[str]]],
    languages: dict[str, str],
    stats_path: Path,
    output_path: Path,
) -> None:
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    stats_path.write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output_path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["item_id", "lang", "coder_id", "vectors"])
        for coder, rows in sorted(keep.items()):
            for item, vectors in sorted(rows.items()):
                writer.writerow(
                    [item, languages[item], coder, ";".join(sorted(vectors))]
                )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate and merge accepted coders' main-round sheets"
    )
    parser.add_argument("sheets", nargs="+", type=Path)
    parser.add_argument("--items", type=Path, default=Path("pack/items.csv"))
    parser.add_argument("--passed", type=Path, default=Path("data/calib_passed.json"))
    parser.add_argument("--stats", type=Path, default=Path("reports/coder_stats.json"))
    parser.add_argument("--output", type=Path, default=Path("data/coding_main.csv"))
    parser.add_argument("--taxonomy", type=Path)
    args = parser.parse_args()

    taxonomy = load_taxonomy(args.taxonomy) if args.taxonomy else load_taxonomy()
    stats, keep, errors, skipped = ingest(
        args.sheets, args.items, args.passed, taxonomy
    )
    languages, _ = _load_items(args.items)
    _write_outputs(stats, keep, languages, args.stats, args.output)

    if errors:
        print(f"{len(errors)} validation errors (showing up to 10):")
        for error in errors[:10]:
            print(f"  {error}")
    print(f"Accepted {len(keep)} | skipped at calibration {len(skipped)}")
    for coder, result in sorted(stats.items()):
        status = f"excluded — {result['reason']}" if result["excluded"] else "accepted"
        print(
            f"  {coder}: {result['agreement']} n={result['n_items']} {status}"
        )
    if len(keep) < 2:
        print("Fewer than two active coders remain")
    if errors or len(keep) < 2:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
