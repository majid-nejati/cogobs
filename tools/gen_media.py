"""تصاویر مصنوعی برای آزمون مسیر تصویر."""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SEED = 20260203
DEFAULT_OUT = Path("data/media")
DEFAULT_N = 40


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _document_text(document: dict) -> str:
    body = document.get("body", document.get("text", ""))
    return body if isinstance(body, str) else ""


def generate(
    documents: list[dict],
    out_dir: Path,
    n: int,
    seed: int,
    map_path: Path,
) -> list[dict]:
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default()
    selected = documents[:n]
    media: dict[str, list[str]] = {}
    meta: list[dict] = []

    for document in selected:
        document_id = document["id"]
        path = out_dir / f"{document_id}.png"
        image = Image.new("RGB", (640, 360), (20, 24, 32))
        text = _document_text(document)[:90] or document_id
        # Keep a deterministic jitter so frames are not byte-identical.
        offset = rng.randint(0, 8)
        ImageDraw.Draw(image).text(
            (20 + offset, 20),
            text,
            fill=(240, 240, 240),
            font=font,
        )
        image.save(path)
        media[document_id] = [str(path)]
        meta.append({"doc_id": document_id, "path": str(path)})

    map_path.parent.mkdir(parents=True, exist_ok=True)
    with map_path.open("w", encoding="utf-8") as handle:
        json.dump(media, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Synthesize PNG media frames for image-path tests"
    )
    parser.add_argument(
        "--documents",
        type=Path,
        default=Path("data/documents_synth.jsonl"),
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--map", type=Path, default=Path("data/media_map.json"))
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    documents = _read_jsonl(args.documents)
    meta = generate(documents, args.out, args.n, args.seed, args.map)
    print(f"{len(meta)} تصویر در {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
