"""Settle a prediction with hit, miss, partial, or void outcome."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cogobs.l4 import ledger

VALID = {"hit", "miss", "partial", "void"}
LEDGER = Path("data/prediction_ledger.jsonl")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Settle a prediction with hit, miss, partial, or void outcome"
    )
    parser.add_argument("--id", required=True, help="Prediction ID")
    parser.add_argument("--outcome", required=True, choices=sorted(VALID))
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    args = parser.parse_args(argv)

    if not ledger.score(str(args.ledger), args.id, args.outcome):
        print(f"شناسهٔ پیش‌بینی یافت نشد: {args.id}", file=sys.stderr)
        return 1
    print(f"پیش‌بینی {args.id} تسویه شد: {args.outcome}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
