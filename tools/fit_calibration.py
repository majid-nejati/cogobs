import argparse
import json
from pathlib import Path

from cogobs.l2.calibrate import CalibratorRegistry


def read_pairs(
    path: Path,
) -> tuple[
    dict[tuple[str, str], list[tuple[float, int]]],
    dict[tuple[str, str], list[tuple[float, int]]],
]:
    with path.open(encoding="utf-8") as source:
        raw = json.load(source)
    if not isinstance(raw, dict):
        raise TypeError("Calibration pairs must be a JSON object")

    fit_pairs = {}
    holdout_pairs = {}
    for cell, cell_data in raw.items():
        if not isinstance(cell, str) or cell.count("|") != 1:
            raise ValueError(f"Invalid calibration cell key: {cell}")
        family, lang = cell.split("|")
        if isinstance(cell_data, list):
            fit_rows, holdout_rows = cell_data, []
        elif isinstance(cell_data, dict):
            fit_rows = cell_data.get("fit")
            holdout_rows = cell_data.get("holdout")
            if not isinstance(fit_rows, list) or not isinstance(holdout_rows, list):
                raise TypeError(f"Cell {cell} must provide fit and holdout lists")
        else:
            raise TypeError(f"Calibration data for {cell} must be an object")

        key = (family, lang)
        fit_pairs[key] = _parse_samples(cell, fit_rows)
        holdout_pairs[key] = _parse_samples(cell, holdout_rows)
    return fit_pairs, holdout_pairs


def _parse_samples(cell: str, samples: list) -> list[tuple[float, int]]:
    parsed = []
    for sample in samples:
        if not isinstance(sample, list) or len(sample) != 2:
            raise ValueError(f"Samples for {cell} must be [p_raw, label] pairs")
        probability, label = sample
        if isinstance(label, bool) or (
            isinstance(label, (int, float)) and label in (0, 1)
        ):
            label_value = int(label)
        else:
            raise ValueError(f"Calibration labels for {cell} must be 0 or 1")
        parsed.append((probability, label_value))
    return parsed


def fit_calibration(
    fit_pairs: dict,
    holdout_pairs: dict,
    output: Path,
    report_path: Path,
) -> dict:
    registry = CalibratorRegistry()
    fitted = {}
    for (family, lang), samples in fit_pairs.items():
        if registry.fit(
            family,
            lang,
            [probability for probability, _ in samples],
            [label for _, label in samples],
        ):
            fitted[f"{family}|{lang}"] = len(samples)

    holdout_cells = {}
    total_holdout = 0
    total_brier = 0.0
    total_raw_brier = 0.0
    for (family, lang), samples in holdout_pairs.items():
        cell_brier = 0.0
        cell_raw_brier = 0.0
        for probability, label in samples:
            calibrated = registry.apply(family, lang, probability)
            cell_brier += (calibrated - label) ** 2
            cell_raw_brier += (probability - label) ** 2
        count = len(samples)
        total_holdout += count
        total_brier += cell_brier
        total_raw_brier += cell_raw_brier
        if count:
            holdout_cells[f"{family}|{lang}"] = {
                "n": count,
                "brier": round(cell_brier / count, 6),
                "raw_brier": round(cell_raw_brier / count, 6),
            }

    output.parent.mkdir(parents=True, exist_ok=True)
    registry.save(output)
    report = {
        "fitted_cells": fitted,
        "skipped_cells": dict(sorted(registry.skipped.items())),
        "holdout_n": total_holdout,
        "holdout_brier": round(total_brier / total_holdout, 6)
        if total_holdout
        else None,
        "holdout_raw_brier": round(total_raw_brier / total_holdout, 6)
        if total_holdout
        else None,
        "holdout_cells": holdout_cells,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit family-language calibration curves")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/calibration.json"))
    parser.add_argument(
        "--report", type=Path, default=Path("reports/calibration_fit.json")
    )
    args = parser.parse_args()

    resolved_paths = {
        args.input.resolve(),
        args.output.resolve(),
        args.report.resolve(),
    }
    if len(resolved_paths) != 3:
        raise ValueError("Calibration input, artifact, and report paths must differ")
    fit_pairs, holdout_pairs = read_pairs(args.input)
    report = fit_calibration(
        fit_pairs,
        holdout_pairs,
        args.output,
        args.report,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
