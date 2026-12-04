"""Build final gold labels from completed adjudication rows."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from cogobs.taxonomy.loader import LANGUAGES, Taxonomy
from cogobs.taxonomy.loader import load as load_taxonomy


def build_gold(
    adjudication_path: Path,
    output_path: Path,
    taxonomy: Taxonomy,
) -> dict[str, dict[str, Any]]:
    valid_vectors = {
        vector.id for family in taxonomy.families() for vector in taxonomy.in_family(family)
    }
    gold: dict[str, dict[str, Any]] = {}
    with adjudication_path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"item_id", "lang", "final"}
        if reader.fieldnames is None:
            raise ValueError(f"{adjudication_path} is missing a CSV header")
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(
                f"{adjudication_path} is missing columns: {', '.join(sorted(missing))}"
            )
        for row_number, row in enumerate(reader, start=2):
            item = row["item_id"].strip() if row["item_id"] else ""
            lang = row["lang"].strip() if row["lang"] else ""
            final = row["final"].strip() if row["final"] else ""
            if not item or not lang:
                raise ValueError(
                    f"{adjudication_path}:{row_number} has empty item_id or lang"
                )
            if lang not in LANGUAGES:
                raise ValueError(f"{adjudication_path}:{row_number} has unsupported lang {lang}")
            if not final:
                continue
            if item in gold:
                raise ValueError(f"{adjudication_path}:{row_number} duplicates item {item}")
            vectors = {vector.strip() for vector in final.split(";") if vector.strip()}
            unknown = vectors - valid_vectors
            if unknown:
                raise ValueError(
                    f"{adjudication_path}:{row_number} has unknown vectors: "
                    f"{', '.join(sorted(unknown))}"
                )
            gold[item] = {"lang": lang, "vectors": sorted(vectors)}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("x", encoding="utf-8") as output:
        json.dump(gold, output, ensure_ascii=False, indent=2)
        output.write("\n")
    return gold


def main() -> None:
    parser = argparse.ArgumentParser(description="Build gold labels from adjudication")
    parser.add_argument("--input", type=Path, default=Path("data/adjudication.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/coding_gold.json"))
    parser.add_argument("--taxonomy", type=Path)
    args = parser.parse_args()
    taxonomy = load_taxonomy(args.taxonomy) if args.taxonomy else load_taxonomy()
    gold = build_gold(args.input, args.output, taxonomy)
    print(f"{len(gold)} final labels -> {args.output}")


if __name__ == "__main__":
    main()
