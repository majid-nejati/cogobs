"""Falsifiable prediction templates by trap stage."""
from __future__ import annotations

TEMPLATES = {
    "seeding": (
        "تا {h} روز، تعداد اسناد متمایز حامل این جفت بردار حداقل ۲ برابر "
        "مقدار امروز ({n}) می‌شود"
    ),
    "consolidation": (
        "تا {h} روز، این جفت بردار در حداقل یک رسانهٔ سطح دوم "
        "بازنشر می‌شود و لیفت آن زیر {lift} نمی‌افتد"
    ),
    "stabilization": (
        "تا {h} روز، خروج از جفت بدون تغییر بیرونی رخ نمی‌دهد "
        "(لیفت بالای ۱٫۰ می‌ماند)"
    ),
}

DEFAULT_HORIZON = {"seeding": 14, "consolidation": 21, "stabilization": 30}
PRED_MIN_TI = 0.30
PRED_MIN_DOCS = 2


def claim(stage: str, horizon: int, docs: int, lift: float) -> str:
    return TEMPLATES[stage].format(h=horizon, n=docs, lift=lift)
