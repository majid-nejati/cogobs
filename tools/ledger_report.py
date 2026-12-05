"""Report prediction quality using Brier score and TI-geometric buckets."""
from __future__ import annotations

import argparse
import json
import math
import sys
from itertools import pairwise
from pathlib import Path

LEDGER = Path("data/prediction_ledger.jsonl")
OUTPUT = Path("reports/ledger.json")
BUCKETS = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)]
VALUE = {"hit": 1.0, "partial": 0.5, "miss": 0.0}
VALID_OUTCOMES = {*VALUE, "void"}


def _read_rows(path: Path) -> list[dict]:
    try:
        with path.open(encoding="utf-8") as source:
            rows = []
            for line_number, line in enumerate(source, start=1):
                if not line.strip():
                    continue
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise TypeError(f"{path}:{line_number} must be a JSON object")
                if "outcome" not in row:
                    raise ValueError(f"{path}:{line_number} is missing outcome")
                outcome = row["outcome"]
                if outcome is not None and (
                    not isinstance(outcome, str) or outcome not in VALID_OUTCOMES
                ):
                    raise ValueError(
                        f"{path}:{line_number} has invalid outcome {outcome!r}"
                    )
                rows.append(row)
            return rows
    except FileNotFoundError:
        return []


def _ti_geo(row: dict, index: int) -> float:
    threshold = row.get("threshold")
    if not isinstance(threshold, dict):
        raise TypeError(f"Scored ledger row {index} needs a threshold object")
    value = threshold.get("ti_geo")
    if value is None:
        raise ValueError(f"Scored ledger row {index} needs ti_geo in [0, 1]")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"Scored ledger row {index} ti_geo must be numeric")
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"Scored ledger row {index} needs ti_geo in [0, 1]")
    return float(value)


def _mono(buckets: list[dict]) -> bool | None:
    rates = [bucket["hit_rate"] for bucket in buckets if bucket["hit_rate"] is not None]
    return (
        all(left <= right + 1e-9 for left, right in pairwise(rates))
        if len(rates) >= 2
        else None
    )


def build_report(rows: list[dict]) -> dict:
    scored = [row for row in rows if row["outcome"] in VALUE]
    scored_with_ti = [
        (row, _ti_geo(row, index))
        for index, row in enumerate(rows, start=1)
        if row["outcome"] in VALUE
    ]
    brier = (
        round(
            sum(
                (ti_geo - VALUE[row["outcome"]]) ** 2
                for row, ti_geo in scored_with_ti
            )
            / len(scored_with_ti),
            4,
        )
        if scored_with_ti
        else None
    )

    buckets = []
    for lower, upper in BUCKETS:
        selected = [
            row
            for row, ti_geo in scored_with_ti
            if lower <= ti_geo < upper
        ]
        hits = sum(1 for row in selected if row["outcome"] == "hit")
        buckets.append(
            {
                "lo": lower,
                "hi": upper,
                "n": len(selected),
                "hit_rate": round(hits / len(selected), 3) if selected else None,
            }
        )

    return {
        "n": len(rows),
        "scored": len(scored),
        "brier": brier,
        "buckets": buckets,
        "monotone": _mono(buckets) if scored else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report prediction quality by TI-geometric buckets"
    )
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)

    rows = _read_rows(args.ledger)
    report = build_report(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"{report['n']} پیش‌بینی | تسویه {report['scored']} | "
        f"Brier {report['brier']}"
    )
    for bucket in report["buckets"]:
        if bucket["n"]:
            print(
                f"  ti_geo {bucket['lo']:.1f}–{bucket['hi']:.1f}: "
                f"n={bucket['n']} نرخ={bucket['hit_rate']}"
            )
    print(f"یکنوایی: {report['monotone']}")
    return 0 if report["brier"] is not None and report["brier"] < 0.25 else 1


if __name__ == "__main__":
    sys.exit(main())
