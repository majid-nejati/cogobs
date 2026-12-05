import argparse
import csv
import json
import shutil
from pathlib import Path
from typing import Any

from cogobs.coding.definitions import write_sheet
from cogobs.coding.key import write_key
from cogobs.coding.pack import Task, build_map, build_tasks, coverage
from cogobs.coding.registry import write_template
from cogobs.config import load as load_config
from cogobs.taxonomy.loader import Taxonomy
from cogobs.taxonomy.loader import load as load_taxonomy


def _read_documents(path: Path) -> list[dict[str, Any]]:
    documents = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                document = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number} contains invalid JSON") from error
            if not isinstance(document, dict):
                raise TypeError(f"{path}:{line_number} must be a JSON object")
            if "body" not in document and isinstance(document.get("text"), str):
                document["body"] = document["text"]
            documents.append(document)
    return documents


def _write_csv(
    path: Path,
    fieldnames: list[str],
    rows: list[dict[str, str]],
) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_pack(
    docs: list[dict[str, Any]],
    taxonomy: Taxonomy,
    families: list[str],
    langs: list[str],
    output_dir: Path,
    seed: int = 20260203,
    coders_per_lang: int = 3,
    map_path: Path | None = None,
) -> tuple[int, int, int, int, dict[str, int]]:
    if type(coders_per_lang) is not int or coders_per_lang < 1:
        raise ValueError("coders_per_lang must be a positive integer")
    tasks = build_tasks(docs, families, langs, seed=seed)
    if not tasks:
        raise ValueError("No coding tasks matched the requested families and languages")
    missing_langs = set(langs) - {task.lang for task in tasks}
    if missing_langs:
        raise ValueError(
            f"No coding tasks for requested languages: {', '.join(sorted(missing_langs))}"
        )

    unknown_families = set(families) - set(taxonomy.families())
    if unknown_families:
        raise ValueError(f"Unknown taxonomy families: {', '.join(sorted(unknown_families))}")
    pack_map = build_map(tasks, docs)
    map_path = map_path or output_dir.parent / "data" / "pack_map.json"

    destinations = {
        "items": output_dir / "items.csv",
        "calib_sheet": output_dir / "calib_sheet.csv",
        "main_sheet": output_dir / "main_sheet.csv",
        "key": output_dir / "calib_key.csv",
        "definitions": output_dir / "definitions.csv",
        "instructions": output_dir / "instructions.md",
        "registry": output_dir / "coders.csv",
    }
    coder_files: dict[Path, list[Task]] = {}
    for lang in langs:
        language_tasks = [task for task in tasks if task.lang == lang]
        for index in range(1, coders_per_lang + 1):
            coder_id = f"{lang}_{index}"
            coder_dir = output_dir / "coders" / coder_id
            for name in ("items.csv", "calib_sheet.csv", "main_sheet.csv", "definitions.csv", "instructions.md"):
                coder_files[coder_dir / name] = language_tasks

    instructions_template = (
        Path(__file__).resolve().parents[1] / "pack" / "instructions.md"
    )
    pack_output_paths = [
        *destinations.values(),
        *coder_files,
    ]
    if map_path.resolve() in {path.resolve() for path in pack_output_paths}:
        raise ValueError("pack_map output must not overlap a pack output file")
    existing = [
        str(path)
        for path in [*pack_output_paths, map_path]
        if path.exists() and path.resolve() != instructions_template.resolve()
    ]
    if existing:
        raise FileExistsError(f"Refusing to overwrite: {', '.join(existing)}")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "returns").mkdir(parents=True, exist_ok=True)
    map_path.parent.mkdir(parents=True, exist_ok=True)
    n_slots = write_template(
        langs, destinations["registry"], slots_per_lang=coders_per_lang
    )
    print(f"{n_slots} جایگاه کدگذار")
    with map_path.open("x", encoding="utf-8") as output:
        json.dump(pack_map, output, ensure_ascii=False, indent=2)
        output.write("\n")
    if destinations["instructions"].resolve() != instructions_template.resolve():
        shutil.copyfile(instructions_template, destinations["instructions"])

    items = [
        {
            "item_id": task.item_id,
            "round": task.round,
            "lang": task.lang,
            "family": task.family,
            "text": task.text,
        }
        for task in tasks
    ]
    _write_csv(
        destinations["items"],
        ["item_id", "round", "lang", "family", "text"],
        items,
    )

    sheet_fields = ["item_id", "coder_id", "vectors", "confidence", "seconds"]
    for round_name in ("calib", "main"):
        sheet_rows = [
            {"item_id": task.item_id, "coder_id": "", "vectors": "", "confidence": "", "seconds": ""}
            for task in tasks
            if task.round == round_name
        ]
        _write_csv(destinations[f"{round_name}_sheet"], sheet_fields, sheet_rows)

    key_count = write_key(
        tasks,
        pack_map,
        destinations["key"],
    )
    definition_count = write_sheet(
        taxonomy, families, langs, destinations["definitions"]
    )

    for path, data in coder_files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.name == "instructions.md":
            shutil.copyfile(instructions_template, path)
        elif path.name == "definitions.csv":
            write_sheet(taxonomy, families, [path.parent.name.split("_", 1)[0]], path)
        elif path.name == "items.csv":
            language_tasks = data
            _write_csv(
                path,
                ["item_id", "round", "lang", "family", "text"],
                [
                    {
                        "item_id": task.item_id,
                        "round": task.round,
                        "lang": task.lang,
                        "family": task.family,
                        "text": task.text,
                    }
                    for task in language_tasks
                ],
            )
        else:
            coder_id = path.parent.name
            round_name = "calib" if path.name == "calib_sheet.csv" else "main"
            language_tasks = data
            _write_csv(
                path,
                ["item_id", "coder_id", "vectors", "confidence", "seconds"],
                [
                    {
                        "item_id": task.item_id,
                        "coder_id": coder_id,
                        "vectors": "",
                        "confidence": "",
                        "seconds": "",
                    }
                    for task in language_tasks
                    if task.round == round_name
                ],
            )
    return (
        len(tasks),
        len(pack_map),
        key_count,
        definition_count,
        coverage(tasks),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create separate calibration and main coder pack files"
    )
    parser.add_argument("--input", type=Path, default=Path("data/documents_synth.jsonl"))
    parser.add_argument("--output-dir", type=Path, default=Path("pack"))
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--taxonomy", type=Path)
    parser.add_argument("--families", nargs="+")
    parser.add_argument("--langs", nargs="+")
    parser.add_argument("--seed", type=int, default=20260203)
    parser.add_argument("--coders-per-lang", type=int, default=3)
    parser.add_argument("--map-output", type=Path, default=Path("data/pack_map.json"))
    args = parser.parse_args()

    config = load_config(args.config)
    taxonomy = load_taxonomy(args.taxonomy) if args.taxonomy else load_taxonomy()
    families = args.families or taxonomy.families()
    langs = args.langs or config["langs"]
    item_count, mapping_count, key_count, definition_count, counts = build_pack(
        _read_documents(args.input),
        taxonomy,
        families,
        langs,
        args.output_dir,
        seed=args.seed,
        coders_per_lang=args.coders_per_lang,
        map_path=args.map_output,
    )
    print(
        f"{item_count} items | mapping {mapping_count} | "
        f"key {key_count} | definitions {definition_count}"
    )
    for cell, count in sorted(counts.items()):
        print(f"  {cell:8s} {count}")


if __name__ == "__main__":
    main()
