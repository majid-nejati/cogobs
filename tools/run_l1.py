"""ساخت واحدها و نمونه‌های L1 از متن، تصویر و صدا."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cogobs.l1.build import build
from cogobs.l1.image.templates import Library


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def run(
    source: Path,
    media_path: Path,
    units_path: Path,
    instances_path: Path,
    report_path: Path,
    templates_path: Path | None = None,
) -> dict:
    media = (
        json.loads(media_path.read_text(encoding="utf-8"))
        if media_path.exists()
        else {}
    )
    if not isinstance(media, dict):
        raise TypeError(f"{media_path} must be a JSON object")
    library = (
        Library.load(templates_path)
        if templates_path is not None
        else Library.load()
    )
    result = build(_read_jsonl(source), media, library)
    units = result["units"]
    instances = result["instances"]
    assets = result["assets"]
    images = [a for a in assets if a["kind"] == "image"]
    audio = [a for a in assets if a["kind"] == "audio"]

    _write_jsonl(units_path, units)
    _write_jsonl(instances_path, instances)

    images_usable = sum(1 for image in images if image["usable"])
    audio_usable = sum(1 for item in audio if item["usable"])
    report = {
        "units": len(units),
        "instances": len(instances),
        "from_image": sum(
            1 for instance in instances if instance["source"] == "image"
        ),
        "from_audio": sum(
            1 for instance in instances if instance["source"] == "audio"
        ),
        "assets": len(assets),
        "images": len(images),
        "images_usable": images_usable,
        "images_review": sum(
            1
            for image in images
            if image.get("ocr") and image["ocr"]["needs_review"]
        ),
        "audio": len(audio),
        "audio_usable": audio_usable,
        "multi_instance_units": sum(1 for unit in units if unit["n"] > 1),
        "orphan_units": sum(1 for unit in units if unit["n"] == 0),
        "pass": bool(units) and all(unit["n"] > 0 for unit in units),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print(
        f"{len(units)} واحد | {len(instances)} نمونه | "
        f"دارایی {len(assets)} "
        f"(تصویر {len(images)}/{images_usable}, صدا {len(audio)}/{audio_usable})"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build L1 units/instances from documents and optional media"
    )
    parser.add_argument(
        "source",
        nargs="?",
        type=Path,
        default=Path("data/documents.jsonl"),
    )
    parser.add_argument("--input", type=Path, default=None)
    parser.add_argument(
        "--media", type=Path, default=Path("data/media_map.json")
    )
    parser.add_argument(
        "--units-output", type=Path, default=Path("data/l1_units.jsonl")
    )
    parser.add_argument(
        "--instances-output",
        type=Path,
        default=Path("data/l1_instances.jsonl"),
    )
    parser.add_argument(
        "--report", type=Path, default=Path("reports/l1_ready.json")
    )
    parser.add_argument("--templates", type=Path, default=None)
    args = parser.parse_args(argv)
    source = args.input if args.input is not None else args.source
    run(
        source,
        args.media,
        args.units_output,
        args.instances_output,
        args.report,
        args.templates,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
