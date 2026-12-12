"""ساخت واحدها و نمونه‌های L1 از متن، تصویر و صدا."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l1.build import build
from cogobs.l1.image.templates import Library

DEFAULT_MEDIA = Path("data/media_map.json")
DEFAULT_CONFIG = Path("config/dev.yaml")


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
    *,
    use_media: bool,
    templates_path: Path | None = None,
) -> dict:
    if use_media and media_path.exists():
        media = json.loads(media_path.read_text(encoding="utf-8"))
        if not isinstance(media, dict):
            raise TypeError(f"{media_path} must be a JSON object")
    else:
        media = {}
    if use_media:
        library = (
            Library.load(templates_path)
            if templates_path is not None
            else Library.load()
        )
    else:
        library = Library()
    result = build(_read_jsonl(source), media, library)
    units = result["units"]
    instances = result["instances"]
    assets = result["assets"]
    usable = sum(1 for asset in assets if asset["usable"])
    by_kind = {
        kind: sum(1 for asset in assets if asset["kind"] == kind)
        for kind in ("image", "audio")
    }

    _write_jsonl(units_path, units)
    _write_jsonl(instances_path, instances)

    report = {
        "media_on": use_media,
        "units": len(units),
        "instances": len(instances),
        "from_image": sum(
            1 for instance in instances if instance["source"] == "image"
        ),
        "from_audio": sum(
            1 for instance in instances if instance["source"] == "audio"
        ),
        "assets": len(assets),
        "assets_by_kind": by_kind,
        "assets_usable": usable,
        "assets_review": sum(
            1
            for asset in assets
            if (asset.get("ocr") or {}).get("needs_review")
        ),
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
        f"رسانه={'روشن' if use_media else 'خاموش'}"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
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
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--media", type=Path, default=DEFAULT_MEDIA)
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
    use_media = bool(load_cfg(args.config)["l1"]["media"]) or (
        "--media" in argv
    )
    run(
        source,
        args.media,
        args.units_output,
        args.instances_output,
        args.report,
        use_media=use_media,
        templates_path=args.templates,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
