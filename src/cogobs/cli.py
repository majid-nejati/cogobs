import argparse
import csv
import json
from pathlib import Path

from cogobs.config import load as load_config, validate as validate_config
from cogobs.frames import read_frames, write_frames
from cogobs.taxonomy.loader import load as load_taxonomy

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
FRAMES = ROOT / "data" / "frames" / "frames.jsonl"


def _write_report(name: str, report: dict) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / name).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build_frames() -> int:
    taxonomy = load_taxonomy()
    count = write_frames(FRAMES, taxonomy)
    print(f"Wrote {count} frames to {FRAMES}")
    return count


def bootstrap() -> None:
    config = load_config(str(ROOT / "config" / "dev.yaml"))
    validate_config(config)
    taxonomy = load_taxonomy()
    _write_report(
        "bootstrap.json",
        {
            "status": "ready",
            "config_version": config["version"],
            "taxonomy_vectors": len(taxonomy),
            "taxonomy_families": taxonomy.families(),
        },
    )
    print("Configuration and taxonomy loaded.")


def natural_eval() -> None:
    report = {
        "status": "not_configured",
        "mode": "natural",
        "reason": (
            "No natural-language evaluation dataset or scoring method "
            "is configured."
        ),
    }
    _write_report("natural_eval.json", report)
    print("Natural evaluation not run: dataset and scoring method are not configured.")


def human_eval() -> None:
    coding_sheet = ROOT / "data" / "coding_sheet.csv"
    if coding_sheet.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing coding sheet: {coding_sheet}"
        )
    if not FRAMES.is_file():
        build_frames()
    frames = list(read_frames(FRAMES))

    try:
        output = coding_sheet.open("x", encoding="utf-8-sig", newline="")
    except FileExistsError:
        raise FileExistsError(
            f"Refusing to overwrite existing coding sheet: {coding_sheet}"
        ) from None
    with output:
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "frame_id",
                "lang",
                "text",
                "vector_id",
                "coder_id",
                "label",
                "confidence",
                "notes",
            ],
        )
        writer.writeheader()
        for frame in frames:
            writer.writerow(
                {
                    "frame_id": frame["frame_id"],
                    "lang": frame["lang"],
                    "text": frame["text"],
                    "vector_id": frame["vector_id"],
                }
            )

    _write_report(
        "human_eval.json",
        {
            "status": "template_ready",
            "coding_sheet": str(coding_sheet.relative_to(ROOT)),
            "frames": len(frames),
            "scored": False,
        },
    )
    print(f"Wrote coding template for {len(frames)} frames to {coding_sheet}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CogObs scaffold utilities")
    parser.add_argument(
        "command",
        choices=("frames", "natural-eval", "human-eval", "bootstrap"),
    )
    command = parser.parse_args().command
    if command == "frames":
        build_frames()
    elif command == "natural-eval":
        natural_eval()
    elif command == "human-eval":
        human_eval()
    else:
        bootstrap()


if __name__ == "__main__":
    main()
