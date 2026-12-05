"""Report coding-pack completion, coder coverage, and calibration status."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from cogobs.coding.registry import SLOTS_PER_LANG, missing, read
from cogobs.taxonomy.loader import LANGUAGES

MIN_CODERS = 2
MIN_COMPLETION = 0.80


def _read_csv(path: Path, required: set[str]) -> list[dict[str, str | None]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError(f"{path} is missing a CSV header")
        missing_columns = required - set(reader.fieldnames)
        if missing_columns:
            raise ValueError(
                f"{path} is missing columns: {', '.join(sorted(missing_columns))}"
            )
        return list(reader)


def _required_cell(row: dict[str, str | None], field: str, source: str) -> str:
    value = row[field]
    if value is None or not value.strip():
        raise ValueError(f"{source} has an empty {field}")
    return value.strip()


def build_report(
    items_path: Path,
    returns_dir: Path,
    passed_path: Path,
    registry_path: Path,
    output_path: Path,
    slots_per_lang: int = SLOTS_PER_LANG,
) -> dict[str, Any]:
    target: Counter[str] = Counter()
    item_cell: dict[str, str] = {}
    item_lang: dict[str, str] = {}
    for row_number, row in enumerate(
        _read_csv(items_path, {"item_id", "family", "lang"}), start=2
    ):
        source = f"{items_path}:{row_number}"
        item = _required_cell(row, "item_id", source)
        family = _required_cell(row, "family", source)
        lang = _required_cell(row, "lang", source)
        if lang not in LANGUAGES:
            raise ValueError(f"{source} has unsupported language {lang}")
        if item in item_cell:
            raise ValueError(f"{source} duplicates item_id {item}")
        cell = f"{family}|{lang}"
        item_cell[item] = cell
        item_lang[item] = lang
        target[cell] += 1
    if not target:
        raise ValueError(f"{items_path} contains no coding items")

    returned_items: set[str] = set()
    seen_responses: set[tuple[str, str]] = set()
    coders_by_lang: dict[str, set[str]] = defaultdict(set)
    if returns_dir.exists() and not returns_dir.is_dir():
        raise ValueError(f"{returns_dir} is not a directory")
    return_paths = sorted(returns_dir.glob("*.csv")) if returns_dir.is_dir() else []
    for path in return_paths:
        for row_number, row in enumerate(
            _read_csv(path, {"item_id", "coder_id", "vectors"}), start=2
        ):
            coder = (row["coder_id"] or "").strip()
            if not coder:
                continue
            source = f"{path}:{row_number}"
            item = _required_cell(row, "item_id", source)
            if item not in item_cell:
                raise ValueError(f"{source} contains unknown item_id {item}")
            response_key = (coder, item)
            if response_key in seen_responses:
                raise ValueError(f"{source} duplicates response for {coder}, item {item}")
            seen_responses.add(response_key)
            # A blank vector value is a valid response according to the pack instructions.
            returned_items.add(item)
            coders_by_lang[item_lang[item]].add(coder)

    calibration_checked = passed_path.is_file()
    passed: set[str] = set()
    if calibration_checked:
        loaded_passed = json.loads(passed_path.read_text(encoding="utf-8"))
        if not isinstance(loaded_passed, list) or any(
            not isinstance(coder, str) or not coder for coder in loaded_passed
        ):
            raise ValueError(f"{passed_path} must contain a list of coder IDs")
        passed = set(loaded_passed)

    registry = (
        read(registry_path, slots_per_lang=slots_per_lang)
        if registry_path.is_file()
        else {}
    )
    missing_coders = missing(
        list(LANGUAGES), registry, slots_per_lang=slots_per_lang
    )

    returned_by_cell: Counter[str] = Counter(
        item_cell[item] for item in returned_items
    )
    rows: list[dict[str, Any]] = []
    critical_cells = 0
    for cell, target_count in sorted(target.items()):
        _, lang = cell.rsplit("|", 1)
        done = returned_by_cell[cell]
        completion = round(done / target_count, 3)
        coder_count = len(coders_by_lang.get(lang, set()))
        state = (
            "کم‌کدگذار"
            if coder_count < MIN_CODERS
            else "ناقص"
            if completion < MIN_COMPLETION
            else "در جریان"
        )
        critical_cells += state != "در جریان"
        rows.append(
            {
                "cell": cell,
                "target": target_count,
                "returned": done,
                "completion": completion,
                "coders": coder_count,
                "state": state,
            }
        )

    uncalibrated = sorted(
        {coder for coders in coders_by_lang.values() for coder in coders} - passed
    )
    report = {
        "cells": rows,
        "critical_cells": critical_cells,
        "missing_coders": missing_coders,
        "uncalibrated": uncalibrated,
        "calibration_checked": calibration_checked,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report coding-pack status")
    parser.add_argument("--items", type=Path, default=Path("pack/items.csv"))
    parser.add_argument("--returns", type=Path, default=Path("pack/returns"))
    parser.add_argument("--passed", type=Path, default=Path("data/calib_passed.json"))
    parser.add_argument("--registry", type=Path, default=Path("pack/coders.csv"))
    parser.add_argument("--output", type=Path, default=Path("reports/pack_status.json"))
    parser.add_argument("--slots-per-lang", type=int, default=SLOTS_PER_LANG)
    args = parser.parse_args(argv)

    report = build_report(
        args.items,
        args.returns,
        args.passed,
        args.registry,
        args.output,
        slots_per_lang=args.slots_per_lang,
    )
    for row in report["cells"]:
        print(
            f"{row['cell']:8s} {row['returned']}/{row['target']} "
            f"({row['completion']:.0%}) کدگذار={row['coders']} → {row['state']}"
        )
    print(f"\nکدگذار غایب per lang: {report['missing_coders']}")
    if report["uncalibrated"]:
        print(f"کالیبره‌نشده: {report['uncalibrated']}")
    print(f"سلول بحرانی: {report['critical_cells']}")
    return int(bool(report["critical_cells"] or report["uncalibrated"]))


if __name__ == "__main__":
    raise SystemExit(main())
