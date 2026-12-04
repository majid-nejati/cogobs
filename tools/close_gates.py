"""Report family-language alpha; cells without enough evidence stay unverified."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from cogobs.config import load as load_config
from cogobs.eval.alpha import report
from cogobs.l2.gates import ALPHA_MIN
from cogobs.taxonomy.loader import LANGUAGES, Taxonomy
from cogobs.taxonomy.loader import load as load_taxonomy

MIN_UNITS = 20
MIN_CODERS = 2


def _read_csv(path: Path, fields: set[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError(f"{path} is missing a CSV header")
        missing = fields - set(reader.fieldnames)
        if missing:
            raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")
        return list(reader)


def close_gates(
    items_path: Path,
    codings_path: Path,
    taxonomy: Taxonomy,
    langs: list[str],
    *,
    iterations: int = 500,
    seed: int = 13,
    alpha_min: float = ALPHA_MIN,
) -> dict[str, dict[str, Any]]:
    if not langs or any(lang not in LANGUAGES for lang in langs):
        raise ValueError("langs must contain supported language codes")
    if len(set(langs)) != len(langs):
        raise ValueError("langs must not contain duplicates")
    if type(iterations) is not int or iterations < 1:
        raise ValueError("iterations must be a positive integer")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    if isinstance(alpha_min, bool) or not isinstance(alpha_min, (int, float)):
        raise TypeError("alpha_min must be a number")
    if not 0 <= alpha_min <= 1:
        raise ValueError("alpha_min must be between 0 and 1")
    vector_family = {
        vector.id: vector.family
        for family in taxonomy.families()
        for vector in taxonomy.in_family(family)
    }

    items_by_cell: dict[tuple[str, str], list[str]] = defaultdict(list)
    item_cell: dict[str, tuple[str, str]] = {}
    for row_number, row in enumerate(
        _read_csv(items_path, {"item_id", "lang", "family", "round"}), start=2
    ):
        if row["round"] not in {"calib", "main"}:
            raise ValueError(f"{items_path}:{row_number} has invalid round")
        if row["round"] != "main":
            continue
        item = row["item_id"].strip() if row["item_id"] else ""
        lang = row["lang"].strip() if row["lang"] else ""
        family = row["family"].strip() if row["family"] else ""
        if not item or not family or lang not in langs:
            raise ValueError(f"{items_path}:{row_number} has invalid main-item metadata")
        if family not in taxonomy.families():
            raise ValueError(f"{items_path}:{row_number} has unknown family {family}")
        if item in item_cell:
            raise ValueError(f"{items_path}:{row_number} duplicates item {item}")
        cell = (family, lang)
        item_cell[item] = cell
        items_by_cell[cell].append(item)
    if not items_by_cell:
        raise ValueError(f"{items_path} contains no main-round items")

    by_item: dict[str, dict[str, set[str]]] = defaultdict(dict)
    for row_number, row in enumerate(
        _read_csv(codings_path, {"item_id", "lang", "coder_id", "vectors"}),
        start=2,
    ):
        source = f"{codings_path}:{row_number}"
        item = row["item_id"].strip() if row["item_id"] else ""
        lang = row["lang"].strip() if row["lang"] else ""
        coder = row["coder_id"].strip() if row["coder_id"] else ""
        if not item or not lang or not coder:
            raise ValueError(f"{source} has empty item_id, lang, or coder_id")
        if item not in item_cell:
            raise ValueError(f"{source} is not a known main-round item: {item}")
        family, expected_lang = item_cell[item]
        if lang != expected_lang:
            raise ValueError(f"{source} language does not match item {item}")
        if coder in by_item[item]:
            raise ValueError(f"{source} duplicates coder {coder}, item {item}")
        value = row["vectors"]
        if value is None:
            raise ValueError(f"{source} is missing vectors")
        vectors = {vector.strip() for vector in value.split(";") if vector.strip()}
        unknown = vectors - vector_family.keys()
        if unknown:
            raise ValueError(f"{source} has unknown vectors: {', '.join(sorted(unknown))}")
        wrong_family = {
            vector for vector in vectors if vector_family[vector] != family
        }
        if wrong_family:
            raise ValueError(
                f"{source} has vectors outside family {family}: "
                f"{', '.join(sorted(wrong_family))}"
            )
        by_item[item][coder] = vectors

    output: dict[str, dict[str, Any]] = {}
    for cell in sorted(items_by_cell):
        family, lang = cell
        units: list[list[frozenset[str]]] = []
        coders: set[str] = set()
        for item in items_by_cell[cell]:
            responses = by_item.get(item, {})
            coders.update(responses)
            if len(responses) >= MIN_CODERS:
                units.append(
                    [frozenset(responses[coder]) for coder in sorted(responses)]
                )
        result: dict[str, Any] = report(
            units, iterations=iterations, seed=seed
        )
        result["n_coders"] = len(coders)
        if (
            result["n_units"] < MIN_UNITS
            or len(coders) < MIN_CODERS
            or result["alpha"] is None
            or result["ci_low"] is None
        ):
            result["state"] = "unverified"
        elif result["alpha"] < alpha_min:
            result["state"] = "closed"
        elif result["ci_low"] < alpha_min:
            result["state"] = "edge"
        else:
            result["state"] = "open"
        output[f"{family}|{lang}"] = {
            "family": family,
            "lang": lang,
            **result,
        }
    return output


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute per-family, per-language coding agreement"
    )
    parser.add_argument("--items", type=Path, default=Path("pack/items.csv"))
    parser.add_argument("--input", type=Path, default=Path("data/coding_main.csv"))
    parser.add_argument("--output", type=Path, default=Path("reports/alpha.json"))
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--taxonomy", type=Path)
    parser.add_argument("--iterations", type=int, default=500)
    parser.add_argument("--seed", type=int, default=13)
    args = parser.parse_args()

    config = load_config(args.config)
    taxonomy = load_taxonomy(args.taxonomy) if args.taxonomy else load_taxonomy()
    result = close_gates(
        args.items,
        args.input,
        taxonomy,
        config["langs"],
        iterations=args.iterations,
        seed=args.seed,
        alpha_min=config["gates"]["alpha_min"],
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for key, cell in sorted(result.items()):
        print(
            f"{key:8s} α={cell['alpha']} n={cell['n_units']} "
            f"coders={cell['n_coders']} → {cell['state']}"
        )


if __name__ == "__main__":
    main()
