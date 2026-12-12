"""Register falsifiable predictions from L4 traps."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l4 import ledger
from cogobs.l4.evidence import meets
from cogobs.l4.predict_templates import (
    DEFAULT_HORIZON,
    PRED_MIN_DOCS,
    PRED_MIN_TI,
    claim,
)

TRAPS = Path("data/traps.jsonl")
LEDGER = Path("data/prediction_ledger.jsonl")
CONFIG = Path("config/dev.yaml")
MIN_EVIDENCE = "E0"


def _read_traps(path: Path) -> list[dict]:
    traps = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            trap = json.loads(line)
            if not isinstance(trap, dict):
                raise TypeError(f"{path}:{line_number} must be a JSON object")
            traps.append(trap)
    return traps


def existing(path: Path = LEDGER) -> set[tuple[str, int]]:
    try:
        with path.open(encoding="utf-8") as source:
            rows = [json.loads(line) for line in source if line.strip()]
    except FileNotFoundError:
        return set()
    return {(row["operation_id"], row["horizon_days"]) for row in rows}


def register(
    trap: dict,
    horizon: int | None = None,
    ledger_path: Path = LEDGER,
) -> str:
    if horizon is not None and horizon < 1:
        raise ValueError("horizon must be a positive number of days")
    days = horizon if horizon is not None else DEFAULT_HORIZON[trap["stage"]]
    docs = trap["telemetry"]["docs_in_window"]
    text = claim(
        trap["stage"],
        days,
        docs,
        trap.get("lift", 1.0),
    )
    threshold = {
        "ti_raw": trap["ti_raw"],
        "ti_geo": trap["ti_geo"],
        "stage": trap["stage"],
        "docs_at_registration": docs,
    }
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    return ledger.add(
        str(ledger_path),
        trap["operation_id"],
        text,
        days,
        threshold,
    )


def _prediction_min_ti(config_path: Path) -> float:
    config = load_cfg(config_path)
    l4_config = config.get("l4", {})
    if not isinstance(l4_config, dict):
        raise TypeError("config.l4 must be a mapping")
    value = l4_config.get("pred_min_ti", PRED_MIN_TI)
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0 <= value <= 1
    ):
        raise ValueError("config.l4.pred_min_ti must be finite and between 0 and 1")
    return float(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Register falsifiable predictions from L4 traps"
    )
    parser.add_argument("--traps", type=Path, default=TRAPS)
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--config", type=Path, default=CONFIG)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--auto", action="store_true")
    mode.add_argument("--op")
    parser.add_argument("--horizon", type=int)
    args = parser.parse_args(argv)

    if not args.auto and args.op is None:
        parser.print_usage()
        return 1
    if args.auto and args.horizon is not None:
        parser.error("--horizon can only be used with --op")
    if args.horizon is not None and args.horizon < 1:
        parser.error("--horizon must be a positive number of days")

    traps = _read_traps(args.traps)
    if args.auto:
        min_ti = _prediction_min_ti(args.config)
        seen = existing(args.ledger)
        count = 0
        for trap in traps:
            if trap["ti_raw"] < min_ti:
                continue
            if trap["telemetry"]["docs_in_window"] < PRED_MIN_DOCS:
                continue
            if not trap["gate_clean"]:
                continue
            if not meets(trap["evidence"], MIN_EVIDENCE):
                continue
            horizon = DEFAULT_HORIZON[trap["stage"]]
            key = (trap["operation_id"], horizon)
            if key in seen:
                continue
            register(trap, horizon, args.ledger)
            seen.add(key)
            count += 1
        print(f"{count} پیش‌بینی خودکار ثبت شد (آستانهٔ ti_raw ≥ {min_ti})")
        return 0

    trap = next(
        (row for row in traps if row["operation_id"] == args.op),
        None,
    )
    if trap is None:
        print(f"عملیات یافت نشد: {args.op}")
        return 1
    prediction_id = register(trap, args.horizon, args.ledger)
    print(f"ثبت شد {prediction_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
