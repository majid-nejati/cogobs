"""برآورد زمان و هزینه برای اندازهٔ پیکره، بر پایهٔ تأخیر اندازه‌گیری‌شده."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

EMBED_CALLS = 2
CHARS_PER_DOC = 400
TOK_PER_CHAR = 1 / 3.5
LLM_SHARE = 0.10


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n_docs", nargs="?", type=int, default=1000)
    parser.add_argument("price_per_mtok", nargs="?", type=float, default=0.0)
    args = parser.parse_args(argv)
    if args.n_docs < 0:
        parser.error("n_docs must be non-negative")
    if not math.isfinite(args.price_per_mtok) or args.price_per_mtok < 0:
        parser.error("price_per_mtok must be finite and non-negative")

    report_path = Path("reports/backend_doctor.json")
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print("اول make backend-doctor", file=sys.stderr)
        return 1
    if not isinstance(report, dict):
        raise TypeError(f"{report_path} must contain a JSON object")
    p95 = report.get("p95_ms")
    if (
        not isinstance(p95, (int, float))
        or isinstance(p95, bool)
        or not math.isfinite(p95)
        or p95 < 0
    ):
        raise ValueError(f"{report_path} must contain a finite non-negative p95_ms")

    calls = args.n_docs * EMBED_CALLS + args.n_docs * LLM_SHARE
    hours = calls * p95 / 1000 / 3600
    tokens = args.n_docs * LLM_SHARE * CHARS_PER_DOC * TOK_PER_CHAR
    cost = tokens / 1e6 * args.price_per_mtok

    print(
        f"{args.n_docs} سند → {calls:.0f} فراخوانی | {hours:.1f} ساعت | "
        f"{tokens:.0f} توکن | {cost:.2f} واحد پول"
    )
    if hours > 24:
        print("بیش از یک روز تک‌رشته — موازی‌سازی لازم است")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
