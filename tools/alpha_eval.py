import argparse
import json
from pathlib import Path

from cogobs.coding import meets_calibration_threshold
from cogobs.eval import bootstrap_alpha


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate nominal Krippendorff alpha")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=500)
    parser.add_argument("--seed", type=int, default=13)
    args = parser.parse_args()

    units = []
    with args.input.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if line.strip():
                row = json.loads(line)
                labels = row.get("labels") if isinstance(row, dict) else None
                if not isinstance(labels, list):
                    raise ValueError(f"{args.input}:{line_number} needs a labels list")
                units.append(labels)
    report = bootstrap_alpha(units, iterations=args.iterations, seed=args.seed)
    report["calibration_passed"] = meets_calibration_threshold(report["alpha"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Nominal alpha: {report['alpha']}")


if __name__ == "__main__":
    main()
