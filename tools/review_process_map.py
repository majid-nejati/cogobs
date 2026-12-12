"""برگهٔ بازبینی نگاشت بردار→فرایند. --ingest اصلاحات را برمی‌گرداند."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from cogobs.l5.process import PROCESSES, reload_reviewed, weights
from cogobs.taxonomy.loader import load


def emit(csv_path: Path, taxonomy_path: Path | None = None) -> int:
    taxonomy = load() if taxonomy_path is None else load(taxonomy_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["vector", "definition", "current", "final"])
        for vector_id in sorted(taxonomy._v):
            current = ";".join(
                f"P{process}:{weight}"
                for process, weight in sorted(weights(vector_id).items())
            )
            writer.writerow(
                [
                    vector_id,
                    taxonomy.get(vector_id).definition,
                    current,
                    "",
                ]
            )
    return len(taxonomy)


def ingest(csv_path: Path, out_path: Path) -> tuple[int, int]:
    reviewed: dict[str, dict[str, float]] = {}
    bad = 0
    with csv_path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            final = (row.get("final") or "").strip()
            if not final:
                continue
            parts: dict[int, float] = {}
            for chunk in final.split(";"):
                if ":" not in chunk:
                    bad += 1
                    continue
                process_raw, weight_raw = chunk.split(":", 1)
                try:
                    process_id = int(process_raw.strip().lstrip("Pp"))
                    weight = float(weight_raw)
                except ValueError:
                    bad += 1
                    continue
                if process_id not in PROCESSES:
                    bad += 1
                    continue
                parts[process_id] = weight
            if parts:
                total = sum(parts.values()) or 1.0
                reviewed[row["vector"]] = {
                    str(process_id): round(weight / total, 3)
                    for process_id, weight in parts.items()
                }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(reviewed, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    reload_reviewed()
    return len(reviewed), bad


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Emit or ingest the vector→process review sheet"
    )
    parser.add_argument(
        "--ingest",
        action="store_true",
        help="Read filled final column and write reviewed JSON",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("data/process_map_review.csv"),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/process_map_reviewed.json"),
    )
    parser.add_argument(
        "--taxonomy",
        type=Path,
        default=None,
        help="Optional taxonomy JSON override",
    )
    args = parser.parse_args(argv)
    if args.ingest:
        count, bad = ingest(args.csv, args.out)
        print(f"{count} بردار بازبینی‌شده | {bad} خطای قالب")
        return 1 if bad else 0
    count = emit(args.csv, args.taxonomy)
    print(f"{count} بردار → {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
