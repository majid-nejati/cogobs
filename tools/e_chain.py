"""وضعیت نردبان شواهد. کدام پله کم است، برای هر عملیات."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from cogobs.l5.exposure import load as load_exposure
from cogobs.l5.ladder import gaps


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def _load_docs(path: Path) -> dict[str, dict]:
    docs: dict[str, dict] = {}
    for row in _read_jsonl(path):
        doc_id = row.get("id")
        if isinstance(doc_id, str) and doc_id:
            docs[doc_id] = row
    return docs


def _load_exposure(path: Path | None) -> dict:
    if path is None:
        return load_exposure()
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _instance_unit_id(row: dict) -> str | None:
    for key in ("unit_id", "id", "item_id"):
        value = row.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _instance_document_id(row: dict) -> str | None:
    for key in ("document_id", "doc_id"):
        value = row.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def enrich_trap(
    trap: dict,
    by_unit: dict[str, list[dict]],
    docs: dict[str, dict],
) -> dict:
    instances = [
        instance
        for unit_id in trap.get("units", [])
        for instance in by_unit.get(unit_id, [])
    ]
    doc_ids = {
        doc_id
        for instance in instances
        if (doc_id := _instance_document_id(instance)) is not None
    }
    sources = {
        docs[doc_id]["source"]
        for doc_id in doc_ids
        if doc_id in docs and isinstance(docs[doc_id].get("source"), str)
    }
    return {**trap, "_docs": doc_ids, "_sources": sources}


def run(
    traps_path: Path,
    instances_path: Path,
    documents_path: Path,
    reports_dir: Path,
    exposure_path: Path | None = None,
) -> dict:
    traps = _read_jsonl(traps_path)
    instances = _read_jsonl(instances_path)
    docs = _load_docs(documents_path)
    exposure = _load_exposure(exposure_path)

    by_unit: dict[str, list[dict]] = {}
    for instance in instances:
        unit_id = _instance_unit_id(instance)
        if unit_id is not None:
            by_unit.setdefault(unit_id, []).append(instance)

    rows = [
        gaps(enrich_trap(trap, by_unit, docs), exposure, docs) for trap in traps
    ]

    report = {
        "n": len(rows),
        "by_next": dict(Counter(row["next"] for row in rows)),
        "complete_e2": sum(1 for row in rows if row["next"] is None),
        "rows": rows,
    }

    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / "e_chain.json"
    with report_path.open("w", encoding="utf-8") as handle:
        json.dump(
            {
                "n": report["n"],
                "by_next": report["by_next"],
                "complete_e2": report["complete_e2"],
            },
            handle,
            ensure_ascii=False,
            indent=2,
        )
        handle.write("\n")

    print(f"{len(rows)} عملیات | پلهٔ بعد: {report['by_next']}")
    for row in rows[:8]:
        print(
            f"  {row['operation_id']} دارد={row['have']} بعدی={row['next']} "
            f"مسدود={row['blocked_products']}"
        )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report evidence-ladder gaps for each trap operation"
    )
    parser.add_argument("--traps", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument(
        "--instances", type=Path, default=Path("data/l1_instances.jsonl")
    )
    parser.add_argument(
        "--documents", type=Path, default=Path("data/documents_synth.jsonl")
    )
    parser.add_argument(
        "--exposure", type=Path, default=None, help="Override data/exposure.json"
    )
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    run(
        args.traps,
        args.instances,
        args.documents,
        args.reports,
        args.exposure,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
