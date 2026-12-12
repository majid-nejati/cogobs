"""اولین محصول: نقشهٔ شناختی. اگر زنجیرهٔ شواهد کامل نباشد، منتشر نمی‌شود."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cogobs.l5 import map as mp
from cogobs.l5.product import Product, digest, evaluate, new_id


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _render_markdown(product: Product) -> str:
    payload = product.as_dict()
    lines = [
        f"# نقشهٔ شناختی — {product.product_id}",
        "",
        f"> {payload['banner']}",
        "",
        f"سطح شواهد لازم: {product.min_evidence} | وضعیت: {product.status}",
        f"زبان‌ها: {', '.join(product.langs) or '—'}",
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
    json_out: Path,
    markdown_out: Path,
) -> int:
    traps = _read_jsonl(traps_path)
    with l4_path.open(encoding="utf-8") as source:
        l4 = json.load(source)

    hidden: set[str] = set()
    for row in _read_jsonl(cascade_path):
        hidden.update(row.get("hidden", []))

    langs = sorted({lang for trap in traps for lang in trap.get("langs", [])})
    claims = []
    for lang in langs:
        claims.extend(mp.build(traps, hidden, lang))
    product = Product(
        product_id=new_id("map"),
        kind="map",
        langs=langs,
        min_evidence="E1",
        claims=claims,
        provenance={
            "run_id": l4.get("run_id"),
            "traps_sha": digest(traps_path),
            "gate_clean_ops": l4.get("gate_clean"),
            "evidence_mix": l4.get("evidence"),
        },
    )
    evaluate(product)

    json_out.parent.mkdir(parents=True, exist_ok=True)
    markdown_out.parent.mkdir(parents=True, exist_ok=True)
    with json_out.open("w", encoding="utf-8") as output:
        json.dump(product.as_dict(), output, ensure_ascii=False, indent=2)
        output.write("\n")
    markdown_out.write_text(_render_markdown(product), encoding="utf-8")

    if product.status == "blocked":
        print(f"مسدود: {product.stopped_at}")
        return 1

    print(
        f"{product.status} | {len(product.claims)} ادعا | "
        f"متوقف: {product.stopped_at}"
    )
    return 0 if product.status == "published" else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the cognitive-map L5 product from L4 traps"
    )
    parser.add_argument("--traps", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument("--l4", type=Path, default=Path("reports/l4.json"))
    parser.add_argument(
        "--cascade", type=Path, default=Path("reports/cascade.jsonl")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("reports/product_map.json")
    )
    parser.add_argument(
        "--markdown", type=Path, default=Path("reports/product_map.md")
    )
    args = parser.parse_args(argv)
    return run(args.traps, args.l4, args.cascade, args.output, args.markdown)


if __name__ == "__main__":
    sys.exit(main())
