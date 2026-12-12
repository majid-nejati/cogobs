"""برگهٔ واحد وضعیت. یک نگاه، یک گام بعدی. چیزی تولید نمی‌کند."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

LANGS = ("fa", "ar", "en")
PRODUCTS = [
    ("I", "map", "product_map_{l}.json", "E1"),
    ("II", "profile", "product_profile_{l}.json", "E1"),
    ("III", "influence", "product_influence_{l}.json", "E2"),
    ("IV", "protection", "product_protection_{l}.json", "E3"),
    ("V", "autonomy", "product_autonomy_{l}.json", "E4"),
]


def load_json(path: Path, default=None):
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def count_coders(path: Path) -> int:
    if not path.is_file():
        return 0
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return sum(
                1
                for row in csv.DictReader(handle)
                if (row.get("coder_id") or "").strip()
            )
    except OSError:
        return 0


def products(reports_dir: Path) -> list[dict]:
    out: list[dict] = []
    for level, kind, template, required in PRODUCTS:
        by_lang: dict[str, str] = {}
        for lang in LANGS:
            payload = load_json(reports_dir / template.format(l=lang))
            by_lang[lang] = payload["status"] if payload else "not_built"
        out.append(
            {
                "level": level,
                "kind": kind,
                "requires": required,
                "by_lang": by_lang,
            }
        )
    return out


def next_action(status: dict) -> tuple[str, str]:
    if not status["backend_real"]:
        return (
            "backend",
            "بک‌اند واقعی وصل نیست — make backend-real و make backend-doctor",
        )
    if status["coders"] < 2:
        return "coders", "کدگذار کافی نیست — pack/coders.csv و make pack"
    if status["gates_open"] < 1:
        return "gates", "هیچ دروازه‌ای باز نیست — make calib-check و make gates"
    if status["e_chain_complete"] == 0:
        return (
            "exposure",
            "هیچ عملیاتی E2 ندارد — make exposure-template و پر کردن reach",
        )
    if status["published"] == 0:
        return "publish", "شواهد هست ولی محصولی منتشر نشده — گزارش‌ها را ببین"
    return "none", "همه لایه‌ها سبز — بازبینی انسانی محصولات"


def render_markdown(status: dict) -> str:
    lines = [
        "# برگهٔ وضعیت",
        "",
        "> فرضیهٔ تحلیلی، نه ادعای اثبات‌شده",
        "",
        (
            f"بک‌اند: {'واقعی' if status['backend_real'] else 'قلابی'} "
            f"(p95 {status['backend_p95_ms'] or '—'}ms)"
        ),
        f"دروازهٔ باز: {status['gates_open']}/{status['gates_total']}",
        (
            f"کدگذار: {status['coders']} | سلول بحرانی بسته: "
            f"{status['pack_critical'] or '—'}"
        ),
        f"عملیات با نردبان کامل: {status['e_chain_complete']}",
        "",
        "## محصولات",
        "",
        "| سطح | لازم | fa | ar | en |",
        "|---|---|---|---|---|",
    ]
    for product in status["products"]:
        cells = " | ".join(product["by_lang"][lang] for lang in LANGS)
        lines.append(
            f"| {product['level']} | {product['requires']} | {cells} |"
        )
    lines.extend(
        [
            "",
            "## گام بعدی",
            "",
            f"**{status['next_action_detail']}**",
            "",
        ]
    )
    return "\n".join(lines)


def run(
    reports_dir: Path,
    gates_path: Path,
    coders_path: Path,
    brief_json: Path,
    brief_md: Path,
) -> int:
    backend = load_json(reports_dir / "backend_doctor.json", {}) or {}
    summary = load_json(reports_dir / "run_summary.json", {}) or {}
    gates = load_json(gates_path, {}) or {}
    chain = load_json(reports_dir / "e_chain.json", {}) or {}
    pack = load_json(reports_dir / "pack_status.json", {}) or {}
    product_rows = products(reports_dir)

    status = {
        "backend_real": bool(summary.get("backend_real")),
        "backend_p95_ms": backend.get("p95_ms"),
        "coders": count_coders(coders_path),
        "gates_open": sum(
            1 for gate in gates.values() if gate.get("state") == "open"
        ),
        "gates_total": len(gates),
        "e_chain_complete": chain.get("complete_e2", 0),
        "e_chain_next": chain.get("by_next", {}),
        "products": product_rows,
        "published": sum(
            1
            for product in product_rows
            for state in product["by_lang"].values()
            if state == "published"
        ),
        "blocked_products": sum(
            1
            for product in product_rows
            for state in product["by_lang"].values()
            if state == "blocked"
        ),
        "pack_critical": pack.get("critical_cells"),
    }
    code, detail = next_action(status)
    status["next_action"] = code
    status["next_action_detail"] = detail

    brief_json.parent.mkdir(parents=True, exist_ok=True)
    with brief_json.open("w", encoding="utf-8") as handle:
        json.dump(status, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    brief_md.write_text(render_markdown(status), encoding="utf-8")

    print(
        f"منتشر {status['published']} | مسدود {status['blocked_products']} "
        f"| گام بعدی: {code}"
    )
    print(detail)
    return 0 if code == "none" else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Write a single-page ops brief with the next action"
    )
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    parser.add_argument("--gates", type=Path, default=Path("data/gates.json"))
    parser.add_argument("--coders", type=Path, default=Path("pack/coders.csv"))
    parser.add_argument(
        "--brief-json", type=Path, default=Path("reports/brief.json")
    )
    parser.add_argument(
        "--brief-md", type=Path, default=Path("reports/brief.md")
    )
    args = parser.parse_args(argv)
    return run(
        args.reports,
        args.gates,
        args.coders,
        args.brief_json,
        args.brief_md,
    )


if __name__ == "__main__":
    sys.exit(main())
