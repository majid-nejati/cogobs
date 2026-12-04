"""Export items with coder disagreements for manual adjudication."""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def build_adjudication(source_path: Path, output_path: Path) -> int:
    codings: dict[str, dict[str, set[str]]] = defaultdict(dict)
    languages: dict[str, str] = {}
    with source_path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"item_id", "lang", "coder_id", "vectors"}
        if reader.fieldnames is None:
            raise ValueError(f"{source_path} is missing a CSV header")
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(
                f"{source_path} is missing columns: {', '.join(sorted(missing))}"
            )
        for row_number, row in enumerate(reader, start=2):
            item = row["item_id"].strip() if row["item_id"] else ""
            coder = row["coder_id"].strip() if row["coder_id"] else ""
            lang = row["lang"].strip() if row["lang"] else ""
            if not item or not coder or not lang:
                raise ValueError(f"{source_path}:{row_number} has empty required fields")
            if coder in codings[item]:
                raise ValueError(
                    f"{source_path}:{row_number} duplicates coder {coder}, item {item}"
                )
            if item in languages and languages[item] != lang:
                raise ValueError(
                    f"{source_path}:{row_number} has inconsistent language for {item}"
                )
            languages[item] = lang
            value = row["vectors"]
            codings[item][coder] = {
                vector.strip() for vector in (value or "").split(";") if vector.strip()
            }

    destination = output_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    disagreements = [
        item
        for item, coder_rows in sorted(codings.items())
        if len({frozenset(labels) for labels in coder_rows.values()}) > 1
    ]
    with destination.open("x", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["item_id", "lang", "codings", "final"])
        for item in disagreements:
            coder_rows = codings[item]
            formatted = [
                ";".join(sorted(coder_rows[coder])) or "—"
                for coder in sorted(coder_rows)
            ]
            writer.writerow(
                [item, languages[item], " || ".join(formatted), ""]
            )
    return len(disagreements)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a non-overwriting CSV of coder disagreements"
    )
    parser.add_argument("--input", type=Path, default=Path("data/coding_main.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/adjudication.csv"))
    args = parser.parse_args()
    count = build_adjudication(args.input, args.output)
    print(f"{count} items for adjudication -> {args.output}")
    print("After filling final, run: python tools/build_gold_coding.py")


if __name__ == "__main__":
    main()
