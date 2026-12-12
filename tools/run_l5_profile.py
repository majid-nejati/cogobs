"""محصول پروفایل per زبان. U(P|V) از پیکره محاسبه می‌شود."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l5 import profile as pf
from cogobs.l5.process import REVIEWED, weights
from cogobs.l5.product import Product, digest, evaluate, new_id
from cogobs.l5.uncertainty import u_p_given_v


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def run(
    traps_path: Path,
    l4_path: Path,
    cascade_path: Path,
    reports_dir: Path,
    langs: list[str],
    minimum: float,
) -> int:
    traps = _read_jsonl(traps_path)
    with l4_path.open(encoding="utf-8") as source:
        l4 = json.load(source)

    hidden: set[str] = set()
    corpus: list[str] = []
    for row in _read_jsonl(cascade_path):
        hidden.update(row.get("hidden", []))
        corpus.extend(row.get("accepted", []))
    u_map = u_p_given_v(corpus, weights)

    reports_dir.mkdir(parents=True, exist_ok=True)
    index: list[dict] = []
    worst = 0

    for lang in langs:
        product = Product(
            product_id=new_id("prof"),
            kind="profile",
            langs=[lang],
            min_evidence="E1",
            claims=pf.build(traps, hidden, u_map, lang, minimum),
            provenance={
                "run_id": l4.get("run_id"),
                "u_min": minimum,
                "traps_sha": digest(traps_path),
                "u_map": {
                    key: value
                    for key, value in u_map.items()
                    if value["u"] is not None
                },
            },
            provisional=not REVIEWED.exists(),
        )
        evaluate(product)

        json_path = reports_dir / f"product_profile_{lang}.json"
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

    print(json.dumps(index, ensure_ascii=False))
    return worst


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build one process-profile product per configured language"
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
    parser.add_argument(
        "--u-min",
        type=float,
        default=None,
        help="Override config.gates.u_p_given_v_min",
    )
    args = parser.parse_args(argv)
    cfg = load_cfg(args.config)
    langs = args.langs if args.langs is not None else cfg["langs"]
    if not isinstance(langs, list) or not langs:
        raise ValueError("langs must be a non-empty list")
    minimum = (
        args.u_min
        if args.u_min is not None
        else float(cfg["gates"]["u_p_given_v_min"])
    )
    return run(
        args.traps,
        args.l4,
        args.cascade,
        args.reports,
        list(langs),
        minimum,
    )


if __name__ == "__main__":
    sys.exit(main())
