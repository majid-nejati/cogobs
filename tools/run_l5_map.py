"""یک محصول نقشه per زبان. زبانی که ادعا ندارد، محصول مسدود می‌گیرد."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l5 import map as mp
from cogobs.l5.product import Product, digest, evaluate, new_id


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _render_markdown(product: Product, lang: str) -> str:
    payload = product.as_dict()
    lines = [
        f"# نقشهٔ شناختی ({lang}) — {product.product_id}",
        "",
        f"> {payload['banner']}",
        "",
        f"سطح شواهد لازم: {product.min_evidence} | وضعیت: {product.status}",
        "",
    ]
    for claim in product.claims:
        lines.append(f"- **{claim.claim_id}** ({claim.evidence}) {claim.text}")
        lines.append(
            "  بردارها: "
            f"{', '.join(claim.vectors)} | عملیات: {len(claim.operation_ids)}"
        )
    if product.stopped_at:
        lines.extend(["", f"⚠ متوقف در: {product.stopped_at}"])
    return "\n".join(lines) + "\n"


def run(
    traps_path: Path,
    l4_path: Path,
    cascade_path: Path,
    reports_dir: Path,
    langs: list[str],
) -> int:
    traps = _read_jsonl(traps_path)
    with l4_path.open(encoding="utf-8") as source:
        l4 = json.load(source)

    hidden: set[str] = set()
    for row in _read_jsonl(cascade_path):
        hidden.update(row.get("hidden", []))

    reports_dir.mkdir(parents=True, exist_ok=True)
    index: list[dict] = []

    for lang in langs:
        product = Product(
            product_id=new_id("map"),
            kind="map",
            langs=[lang],
            min_evidence="E1",
            claims=mp.build(traps, hidden, lang),
            provenance={
                "run_id": l4.get("run_id"),
                "traps_sha": digest(traps_path),
                "gate_clean_ops": l4.get("gate_clean"),
                "evidence_mix": l4.get("evidence"),
            },
        )
        evaluate(product)

        json_path = reports_dir / f"product_map_{lang}.json"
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
        if product.status == "blocked":
            continue

        markdown_path = reports_dir / f"product_map_{lang}.md"
        markdown_path.write_text(
            _render_markdown(product, lang),
            encoding="utf-8",
        )

    index_path = reports_dir / "products_index.json"
    with index_path.open("w", encoding="utf-8") as output:
        json.dump(index, output, ensure_ascii=False, indent=2)
        output.write("\n")

    for item in index:
        stopped = item["stopped_at"] or ""
        print(f"{item['lang']}: {item['status']} ({item['claims']} ادعا) {stopped}")
    return 0 if any(item["status"] == "published" for item in index) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build one cognitive-map product per configured language"
    )
    parser.add_argument("--traps", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument("--l4", type=Path, default=Path("reports/l4.json"))
    parser.add_argument(
        "--cascade", type=Path, default=Path("reports/cascade.jsonl")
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
    return run(args.traps, args.l4, args.cascade, args.reports, list(langs))


if __name__ == "__main__":
    sys.exit(main())
