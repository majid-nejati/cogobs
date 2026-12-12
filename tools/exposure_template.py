"""قالب exposure.json از عملیات فعلی. ستون reach را دستی پر کن."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def build(traps: list[dict]) -> dict[str, dict]:
    return {
        trap["operation_id"]: {"reach": 0, "source": "", "method": ""}
        for trap in traps
    }


def run(traps_path: Path, out_path: Path) -> int:
    traps = _read_jsonl(traps_path)
    payload = build(traps)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"{len(payload)} عملیات → {out_path} (ستون reach خالی است)")
    return len(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Emit an empty exposure.json template from current traps"
    )
    parser.add_argument("--traps", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/exposure.json"))
    args = parser.parse_args(argv)
    run(args.traps, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
