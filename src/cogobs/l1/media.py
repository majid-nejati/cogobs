"""نرمال‌سازی نگاشت رسانه. رشتهٔ ساده = تصویر (سازگاری عقب‌رو)."""
from __future__ import annotations

KINDS = ("image", "audio")


def entries(raw: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for doc_id, items in raw.items():
        normalized: list[dict] = []
        for item in items if isinstance(items, list) else [items]:
            if isinstance(item, str):
                normalized.append({"path": item, "kind": "image"})
            elif (
                isinstance(item, dict)
                and item.get("path")
                and item.get("kind") in KINDS
            ):
                normalized.append({"path": item["path"], "kind": item["kind"]})
        if normalized:
            out[str(doc_id)] = normalized
    return out
