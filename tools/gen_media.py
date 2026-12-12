"""تصاویر مصنوعی با فونت فارسی و شکل‌دهی RTL در صورت دسترس بودن."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SEED = 20260203
DEFAULT_OUT = Path("data/media")
DEFAULT_N = 40
FONT = Path("data/fonts/Vazirmatn-Regular.ttf")

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def shape(text: str) -> str:
        return get_display(arabic_reshaper.reshape(text))
except ImportError:

    def shape(text: str) -> str:
        return text


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _document_text(document: dict) -> str:
    body = document.get("body", document.get("text", ""))
    return body if isinstance(body, str) else ""


def load_font(size: int, font_path: Path = FONT) -> ImageFont.ImageFont:
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()


def generate(
    documents: list[dict],
    out_dir: Path,
    n: int,
    map_path: Path,
    font_path: Path = FONT,
) -> dict[str, list[dict]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    selected = documents[:n]
    media: dict[str, list[dict]] = {}
    face = load_font(28, font_path)

    for document in selected:
        document_id = document["id"]
        path = out_dir / f"{document_id}.png"
        image = Image.new("RGB", (720, 720), (18, 22, 30))
        draw = ImageDraw.Draw(image)
        draw.rectangle([24, 24, 696, 696], outline=(60, 200, 220), width=3)
        y = 70
        body = _document_text(document)
        for line in body.split(". ")[:6]:
            draw.text(
                (48, y),
                shape(line[:70]),
                fill=(240, 240, 240),
                font=face,
            )
            y += 46
        image.save(path)
        media[document_id] = [{"path": str(path), "kind": "image"}]

    map_path.parent.mkdir(parents=True, exist_ok=True)
    with map_path.open("w", encoding="utf-8") as handle:
        json.dump(media, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return media


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Synthesize PNG media frames with optional Persian font/RTL"
    )
    parser.add_argument(
        "--documents",
        type=Path,
        default=Path("data/documents_synth.jsonl"),
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--map", type=Path, default=Path("data/media_map.json"))
    parser.add_argument("--font", type=Path, default=FONT)
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    documents = _read_jsonl(args.documents)
    media = generate(
        documents,
        args.out,
        args.n,
        args.map,
        font_path=args.font,
    )
    label = "وزیرمتن" if args.font.exists() else "پیش‌فرض"
    print(f"{len(media)} تصویر | فونت={label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
