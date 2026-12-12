"""دروازهٔ کیفیت تصویر. تصویر بد، OCR بد می‌دهد."""
from __future__ import annotations

from PIL import Image, ImageFilter, ImageStat

MIN_SIDE = 200
MIN_EDGE_VAR = 120.0
MAX_ASPECT = 4.0


def check(img: Image.Image) -> dict:
    width, height = img.size
    reasons: list[str] = []
    if min(width, height) < MIN_SIDE:
        reasons.append(f"ابعاد کم: {width}x{height}")
    if max(width, height) / max(1, min(width, height)) > MAX_ASPECT:
        reasons.append("نسبت ابعاد افراطی")
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES)
    # FIND_EDGES invents a one-pixel border gradient even on flat frames.
    inner = edges.crop((1, 1, max(2, edges.width - 1), max(2, edges.height - 1)))
    if ImageStat.Stat(inner).var[0] < MIN_EDGE_VAR:
        reasons.append("تاری/کم‌جزئیات")
    return {
        "ok": not reasons,
        "reasons": reasons,
        "size": [width, height],
    }
