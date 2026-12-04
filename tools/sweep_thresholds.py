import argparse
import csv
import json
from pathlib import Path

from cogobs.calib import select_thresholds
from cogobs.config import load as load_config
from cogobs.eval import threshold_sweep


def main() -> None:
    parser = argparse.ArgumentParser(description="Sweep confidence thresholds on labeled scores")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    rows = []
    with args.input.open(encoding="utf-8-sig", newline="") as source:
        for line_number, row in enumerate(csv.DictReader(source), start=2):
            if row.get("actual", "").lower() not in {"true", "false"}:
                raise ValueError(f"{args.input}:{line_number} actual must be true or false")
            rows.append((float(row["confidence"]), row["actual"].lower() == "true"))
    config = load_config(args.config)
    report = {
        "selected": select_thresholds(rows, config["cost"]),
        "sweep": threshold_sweep(rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Selected thresholds: {report['selected']}")


if __name__ == "__main__":
    main()
