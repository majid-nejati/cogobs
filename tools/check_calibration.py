"""Score calibration responses and list coders cleared for the main round."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from cogobs.coding.key import score


def _read_csv(path: Path, required: set[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError(f"{path} is missing a CSV header")
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")
        return list(reader)


def _parse_vectors(value: str | None, source: str) -> set[str]:
    if value is None:
        raise ValueError(f"{source} is missing its vectors value")
    return {vector.strip() for vector in value.split(";") if vector.strip()}


def _required_cell(row: dict[str, str], field: str, source: str) -> str:
    value = row[field]
    if value is None or not value.strip():
        raise ValueError(f"{source} has an empty {field}")
    return value.strip()


def read_key(path: Path) -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for row_number, row in enumerate(_read_csv(path, {"item_id", "vectors"}), start=2):
        source = f"{path}:{row_number}"
        item = _required_cell(row, "item_id", source)
        if item in result:
            raise ValueError(f"{source} duplicates item_id {item}")
        result[item] = _parse_vectors(row["vectors"], source)
    if not result:
        raise ValueError(f"{path} contains no calibration key rows")
    return result


def read_returns(
    paths: list[Path], key: dict[str, set[str]]
) -> dict[str, dict[str, set[str]]]:
    returns: dict[str, dict[str, set[str]]] = defaultdict(dict)
    for path in paths:
        for row_number, row in enumerate(
            _read_csv(path, {"item_id", "coder_id", "vectors"}), start=2
        ):
            coder = (row["coder_id"] or "").strip()
            if not coder:
                continue
            source = f"{path}:{row_number}"
            item = _required_cell(row, "item_id", source)
            if item not in key:
                raise ValueError(
                    f"{source} contains non-calibration item {item}"
                )
            if item in returns[coder]:
                raise ValueError(
                    f"{source} duplicates response for coder {coder}, item {item}"
                )
            returns[coder][item] = _parse_vectors(row["vectors"], source)
    return dict(returns)


def check_calibration(
    key_path: Path,
    response_paths: list[Path],
    report_path: Path,
    passed_path: Path,
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    key = read_key(key_path)
    results = score(read_returns(response_paths, key), key)
    passed = sorted(coder for coder, result in results.items() if result["passed"])

    report_path.parent.mkdir(parents=True, exist_ok=True)
    passed_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    passed_path.write_text(
        json.dumps(passed, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return results, passed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Score calibration sheets; only passing coders proceed"
    )
    parser.add_argument("sheets", nargs="+", type=Path, help="Completed coder CSV sheets")
    parser.add_argument("--key", type=Path, default=Path("pack/calib_key.csv"))
    parser.add_argument(
        "--report", type=Path, default=Path("reports/calibration_check.json")
    )
    parser.add_argument(
        "--passed", type=Path, default=Path("data/calib_passed.json")
    )
    args = parser.parse_args()

    results, passed = check_calibration(
        args.key, args.sheets, args.report, args.passed
    )
    for coder, result in sorted(results.items()):
        status = "قبول" if result["passed"] else "رد"
        print(f"{coder}: α={result['alpha']} n={result['n']} {status}")
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
