"""فونت وزیرمتن را برای رندر درست فارسی/عربی می‌گیرد."""
from __future__ import annotations

import argparse
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = (
    "https://github.com/rastikerdar/vazirmatn/releases/download/"
    "v33.003/vazirmatn-v33.003.zip"
)
OUT = Path("data/fonts")
WANT = "Vazirmatn-Regular.ttf"


def fetch(url: str = URL, out_dir: Path = OUT, want: str = WANT) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as response:
        blob = response.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        hit = next((name for name in archive.namelist() if name.endswith(want)), None)
        if hit is None:
            raise FileNotFoundError(f"{want} در بسته نبود")
        destination = out_dir / want
        destination.write_bytes(archive.read(hit))
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Download Vazirmatn Regular for Persian/Arabic rendering"
    )
    parser.add_argument("--url", default=URL)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--want", default=WANT)
    args = parser.parse_args(argv)
    try:
        path = fetch(args.url, args.out, args.want)
    except Exception as error:  # noqa: BLE001
        print(f"دریافت نشد: {error} — فونت پیش‌فرض استفاده می‌شود")
        return 1
    print(f"ذخیره شد → {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
