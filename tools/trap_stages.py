"""مرحلهٔ هر عملیات را با پسماند به‌روز می‌کند و گذارها را گزارش می‌دهد."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l4 import state as stage_state
from cogobs.l4.stages import StagePolicy, advance, initial


def _read_traps(path: Path) -> list[dict]:
    traps = []
    seen_operations = set()
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            trap = json.loads(line)
            if not isinstance(trap, dict):
                raise TypeError(f"{path}:{line_number} must be a JSON object")
            operation_id, ti_value = trap.get("operation_id"), trap.get("ti_raw")
            if not isinstance(operation_id, str) or not operation_id:
                raise ValueError(f"{path}:{line_number} needs an operation_id")
            if operation_id in seen_operations:
                raise ValueError(
                    f"{path}:{line_number} duplicates operation {operation_id}"
                )
            if (
                isinstance(ti_value, bool)
                or not isinstance(ti_value, (int, float))
                or not math.isfinite(ti_value)
                or not 0 <= ti_value <= 1
            ):
                raise ValueError(f"{path}:{line_number} needs ti_raw in [0, 1]")
            seen_operations.add(operation_id)
            traps.append(trap)
    return traps


def process(
    traps_path: Path,
    state_path: Path,
    report_path: Path,
    config_path: Path,
) -> dict:
    traps = _read_traps(traps_path)
    policy = StagePolicy.from_cfg(load_cfg(config_path))
    stage_state.PATH = state_path
    previous = stage_state.load()

    current, transitions = {}, []
    for trap in traps:
        operation_id, ti_value = trap["operation_id"], trap["ti_raw"]
        record = previous.get(operation_id)
        if record is None:
            stage, up, down, reason = initial(ti_value, policy), 0, 0, "مقدار اولیه"
        else:
            if not isinstance(record, dict):
                raise TypeError(f"Invalid saved stage state for {operation_id}")
            stage, up, down, reason = advance(
                record["stage"],
                ti_value,
                record["up"],
                record["down"],
                policy,
            )
        if record is not None and stage != record["stage"]:
            transitions.append(
                {
                    "operation_id": operation_id,
                    "from": record["stage"],
                    "to": stage,
                    "ti": ti_value,
                    "reason": reason,
                }
            )
        current[operation_id] = {
            "stage": stage,
            "up": up,
            "down": down,
            "ti": ti_value,
            "reason": reason,
        }

    for trap in traps:
        trap["stage"] = current[trap["operation_id"]]["stage"]
    with traps_path.open("w", encoding="utf-8", newline="\n") as output:
        for trap in traps:
            output.write(json.dumps(trap, ensure_ascii=False) + "\n")

    stage_state.save(current)
    report = {
        "n": len(current),
        "transitions": transitions,
        "stages": {operation_id: record["stage"] for operation_id, record in current.items()},
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="به‌روزرسانی مرحلهٔ عملیات‌ها با پسماند"
    )
    parser.add_argument("--traps", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument("--state", type=Path, default=Path("data/trap_stages.json"))
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("reports/stage_transitions.json"),
    )
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    args = parser.parse_args()

    report = process(args.traps, args.state, args.report, args.config)
    print(f"{report['n']} عملیات | {len(report['transitions'])} گذار")
    for transition in report["transitions"]:
        print(
            f"  {transition['operation_id']} {transition['from']} → "
            f"{transition['to']} (ti={transition['ti']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
