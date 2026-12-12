"""آزمون دود خط لوله. وضعیت مصنوعات L4/L5 را گزارش می‌کند."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from cogobs.cli import bootstrap
from cogobs.config import load as load_cfg

INDEX = Path("reports/products_index.json")
CONFIG = Path("config/dev.yaml")
L1_READY = Path("reports/l1_ready.json")


def load(path: str | Path, default=None):
    target = Path(path)
    if not target.exists():
        return default
    with target.open(encoding="utf-8") as source:
        return json.load(source)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    bootstrap()
    checks: list[tuple[str, bool, str]] = []

    def chk(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, ok, detail))

    l1r = load(L1_READY, {}) or {}
    chk(
        "L1 حالت متن",
        l1r.get("media_on") is False or l1r.get("media_on") is None,
        f"media_on={l1r.get('media_on')}",
    )

    if INDEX.exists():
        with INDEX.open(encoding="utf-8") as source:
            index = json.load(source)
        if not isinstance(index, list):
            chk("محصول L5", False, "products_index.json must be a list")
        else:
            published = [item for item in index if item.get("status") == "published"]
            chk(
                "محصول منتشرشده",
                len(published) >= 1,
                f"{len(published)}/{len(index)}",
            )
            configured = set(load_cfg(CONFIG)["langs"])
            present = {item.get("lang") for item in index}
            chk(
                "هم‌پوشانی زبان محصول",
                present == configured,
                str([item.get("lang") for item in index]),
            )
    else:
        chk("محصول L5", False, "گزارش نیست")

    report = {
        "checks": [
            {"name": name, "ok": ok, "detail": detail}
            for name, ok, detail in checks
        ]
    }
    report_path = Path("reports/doctor.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    for name, ok, detail in checks:
        print(f"{'✓' if ok else '✗'} {name}" + (f" — {detail}" if detail else ""))
    return 0 if all(ok for _, ok, _ in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
