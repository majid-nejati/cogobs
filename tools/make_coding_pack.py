import argparse
import csv
import json
from pathlib import Path

from cogobs.coding import build_tasks, coverage
from cogobs.config import load as load_config
from cogobs.taxonomy.loader import load as load_taxonomy


def _read_documents(path: Path) -> list[dict]:
    documents = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if line.strip():
                document = json.loads(line)
                if not isinstance(document, dict):
                    raise ValueError(f"{path}:{line_number} must be a JSON object")
                if "body" not in document and isinstance(document.get("text"), str):
                    document["body"] = document["text"]
                documents.append(document)
    return documents


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a blinded stratified coding pack")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--seed", type=int, default=20260203)
    args = parser.parse_args()

    config = load_config(args.config)
    taxonomy = load_taxonomy()
    tasks = build_tasks(
        _read_documents(args.input),
        taxonomy.families(),
        config["langs"],
        seed=args.seed,
    )
    if not tasks:
        raise ValueError("No coding tasks matched the requested families and languages")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(
            output,
            fieldnames=["item_id", "lang", "family", "text", "round"],
        )
        writer.writeheader()
        for task in tasks:
            writer.writerow(
                {
                    "item_id": task.item_id,
                    "lang": task.lang,
                    "family": task.family,
                    "text": task.text,
                    "round": task.round,
                }
            )
    print(f"Wrote {len(tasks)} tasks; coverage: {coverage(tasks)}")


if __name__ == "__main__":
    main()
