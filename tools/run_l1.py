import argparse
import json
from pathlib import Path

from cogobs.l1 import deduplicate, extract_units


def _read_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError(f"{path}:{line_number} must be a JSON object")
                records.append(value)
    return records


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as output:
        for record in records:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Deduplicate documents and extract L1 units")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--units-output", type=Path, required=True)
    parser.add_argument("--duplicates-output", type=Path, required=True)
    args = parser.parse_args()

    documents, duplicates = deduplicate(_read_jsonl(args.input))
    units = [unit for document in documents for unit in extract_units(document)]
    _write_jsonl(args.units_output, units)
    args.duplicates_output.parent.mkdir(parents=True, exist_ok=True)
    args.duplicates_output.write_text(
        json.dumps(duplicates, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Prepared {len(units)} units from {len(documents)} unique documents.")


if __name__ == "__main__":
    main()
