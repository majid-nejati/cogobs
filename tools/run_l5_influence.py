"""محصول سطح III. بدون exposure.json همه چیز مسدود و صریح است."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l5 import influence as inf
from cogobs.l5.exposure import upgrade
from cogobs.l5.product import Product, digest, evaluate, new_id


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _load_exposure(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def run(
    traps_path: Path,
    l4_path: Path,
    cascade_path: Path,
    exposure_path: Path,
    reports_dir: Path,
    langs: list[str],
) -> int:
    traps = _read_jsonl(traps_path)
    with l4_path.open(encoding="utf-8") as source:
        l4 = json.load(source)
    exposure = _load_exposure(exposure_path)

    hidden: set[str] = set()
    for row in _read_jsonl(cascade_path):
        hidden.update(row.get("hidden", []))

    reports_dir.mkdir(parents=True, exist_ok=True)
    index: list[dict] = []
    worst = 0

    for lang in langs:
        product = Product(
            product_id=new_id("inf"),
            kind="influence",
            langs=[lang],
            min_evidence="E2",
            provisional=not exposure,
            claims=inf.build(
                traps,
                hidden,
                lang,
                lambda level, op_id, data=exposure: upgrade(level, op_id, data),
            ),
            provenance={
                "run_id": l4.get("run_id"),
                "exposure_rows": len(exposure),
                "traps_sha": digest(traps_path),
            },
        )
        evaluate(product)

        json_path = reports_dir / f"product_influence_{lang}.json"
        with json_path.open("w", encoding="utf-8") as output:
            json.dump(product.as_dict(), output, ensure_ascii=False, indent=2)
            output.write("\n")

        index.append(
            {
                "lang": lang,
                "status": product.status,
                "claims": len(product.claims),
                "stopped_at": product.stopped_at,
            }
        )
        worst = max(worst, int(product.status == "blocked"))

    index_path = reports_dir / "products_influence_index.json"
    with index_path.open("w", encoding="utf-8") as output:
        json.dump(index, output, ensure_ascii=False, indent=2)
        output.write("\n")

    for item in index:
        stopped = item["stopped_at"] or ""
        print(f"{item['lang']}: {item['status']} ({item['claims']}) {stopped}")
    if not exposure:
        print(
            "دادهٔ مواجهه نیست — data/exposure.json را با tools/exposure_template.py بساز"
        )
    return worst


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build one influence product per configured language"
    )
    parser.add_argument("--traps", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument("--l4", type=Path, default=Path("reports/l4.json"))
    parser.add_argument(
        "--cascade", type=Path, default=Path("reports/cascade.jsonl")
    )
    parser.add_argument(
        "--exposure", type=Path, default=Path("data/exposure.json")
    )
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    parser.add_argument(
        "--langs",
        nargs="+",
        help="Override config langs for this run",
    )
    args = parser.parse_args(argv)
    langs = args.langs if args.langs is not None else load_cfg(args.config)["langs"]
    if not isinstance(langs, list) or not langs:
        raise ValueError("langs must be a non-empty list")
    return run(
        args.traps,
        args.l4,
        args.cascade,
        args.exposure,
        args.reports,
        list(langs),
    )


if __name__ == "__main__":
    sys.exit(main())
