"""L4 در حالت پروکسی. تاریخ‌دار، با دروازه و اصلاح هم‌خطی."""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l2.gates import GateBoard
from cogobs.l4 import archetypes, collinear, evidence, history, hysteresis, ledger, ti
from cogobs.l4 import state as st
from cogobs.l4.dimensionality import report as dim_report
from cogobs.l4.lang import dominant, present
from cogobs.l4.stages import LADDER, StagePolicy, initial
from cogobs.l4.tuple import Telemetry, adversarial, barrier, lock_in, reinforcement

MIN_UNITS_PER_OP = 2
DEFAULT_LEDGER = Path("data/prediction_ledger.jsonl")


def _read_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise TypeError(f"{path}:{line_number} must be a JSON object")
            records.append(row)
    return records


def _read_edges(path: Path) -> dict[tuple[str, str], list[float]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list):
        raise TypeError(f"{path} must contain a JSON array of L3 edges")

    operations: dict[tuple[str, str], list[float]] = defaultdict(list)
    for index, edge in enumerate(value, start=1):
        if not isinstance(edge, dict):
            raise TypeError(f"{path}: edge {index} must be a JSON object")
        source, target = edge.get("source"), edge.get("target")
        if (
            not isinstance(source, str)
            or not source
            or not isinstance(target, str)
            or not target
            or source == target
        ):
            raise ValueError(f"{path}: edge {index} needs distinct source/target IDs")
        lift = edge.get("lift")
        if (
            isinstance(lift, bool)
            or not isinstance(lift, (int, float))
            or not math.isfinite(lift)
        ):
            raise ValueError(f"{path}: edge {index} needs a finite numeric lift")
        operations[tuple(sorted((source, target)))].append(float(lift))
    return dict(operations)


def _read_units(path: Path) -> list[dict]:
    units = []
    seen_ids = set()
    for line_number, row in enumerate(_read_jsonl(path), start=1):
        unit_id = row.get("id", row.get("item_id"))
        doc_id = row.get("doc_id", unit_id)
        if not isinstance(unit_id, str) or not unit_id:
            raise ValueError(f"{path}:{line_number} needs a non-empty unit id")
        if unit_id in seen_ids:
            raise ValueError(f"{path}:{line_number} duplicates unit {unit_id}")
        if not isinstance(doc_id, str) or not doc_id:
            raise ValueError(f"{path}:{line_number} needs a non-empty doc_id")
        if "accepted" not in row and "vectors" not in row:
            raise ValueError(f"{path}:{line_number} is missing vectors")
        vectors = row.get("accepted", row.get("vectors", []))
        if not isinstance(vectors, (list, tuple, set)) or any(
            not isinstance(vector, str) or not vector for vector in vectors
        ):
            raise ValueError(f"{path}:{line_number} vectors must be string IDs")
        timestamp = row.get("timestamp")
        if timestamp is not None and (not isinstance(timestamp, str) or not timestamp):
            raise ValueError(f"{path}:{line_number} timestamp must be a non-empty string")
        seen_ids.add(unit_id)
        units.append(
            {
                "unit_id": unit_id,
                "doc_id": doc_id,
                "vectors": set(vectors),
                "timestamp": timestamp,
            }
        )
    return units


def _parse_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"Invalid timestamp: {value!r}") from error
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _read_docs(path: Path | None) -> dict[str, dict]:
    if path is None:
        return {}
    docs: dict[str, dict] = {}
    for line_number, row in enumerate(_read_jsonl(path), start=1):
        document_id = row.get("id")
        if not isinstance(document_id, str) or not document_id:
            raise ValueError(f"{path}:{line_number} needs a non-empty id")
        source = row.get("source")
        if source is not None and (not isinstance(source, str) or not source):
            raise ValueError(f"{path}:{line_number} source must be a non-empty string")
        docs[document_id] = row
    return docs


def _operation_raw(
    pair: tuple[str, str],
    lifts: list[float],
    units: list[dict],
    docs: dict[str, dict],
) -> dict | None:
    vectors_by_doc: dict[str, set[str]] = defaultdict(set)
    for unit in units:
        vectors_by_doc[unit["doc_id"]].update(unit["vectors"])

    doc_ids = {
        doc_id
        for doc_id, vectors in vectors_by_doc.items()
        if set(pair).issubset(vectors)
    }
    relevant = [unit for unit in units if unit["doc_id"] in doc_ids]
    if len(relevant) < MIN_UNITS_PER_OP:
        return None

    operation_vectors = set(pair)
    for doc_id in doc_ids:
        operation_vectors.update(vectors_by_doc[doc_id])
    timestamps = sorted(
        _parse_timestamp(unit["timestamp"])
        for unit in relevant
        if unit["timestamp"] is not None
    )
    gaps = [
        (later - earlier).total_seconds() / 60
        for earlier, later in pairwise(timestamps)
    ]
    sources = {
        docs[doc_id]["source"] if doc_id in docs and "source" in docs[doc_id] else doc_id
        for doc_id in doc_ids
    }
    degenerate = int(len(doc_ids) > 1 and len(sources) < len(doc_ids))

    telemetry = Telemetry(
        docs_in_window=len(doc_ids),
        distinct_sources=len(sources),
        mean_instances_per_doc=round(len(relevant) / len(doc_ids), 3),
        median_gap_min=round(statistics.median(gaps), 1) if gaps else 0.0,
        friction_events=0,
    )
    i_r, d_c, grad = reinforcement(operation_vectors, telemetry)
    return {
        "pair": pair,
        "operation_id": f"op_{'_'.join(pair)[:16]}",
        "edge_vectors": list(pair),
        "vectors": operation_vectors,
        "doc_ids": doc_ids,
        "sources": sources,
        "telemetry": telemetry,
        "i_r": i_r,
        "d_c": d_c,
        "grad": grad,
        "lock": lock_in(operation_vectors),
        "bar": barrier(operation_vectors),
        "adv": adversarial(operation_vectors),
        "lift": round(statistics.mean(lifts), 3),
        "archetype": archetypes.match(operation_vectors),
        "degenerate_telemetry": degenerate,
    }


def run(
    edges_path: Path,
    cascade_path: Path,
    output_path: Path,
    report_path: Path,
    ledger_path: Path,
    state_path: Path,
    config_path: Path,
    documents_path: Path | None = None,
    gates_path: Path | None = Path("data/gates.json"),
    history_path: Path = Path("data/traps_history.jsonl"),
    strict: bool = False,
) -> int:
    operations = _read_edges(edges_path)
    units = _read_units(cascade_path)
    docs = _read_docs(documents_path)
    policy = StagePolicy.from_cfg(load_cfg(config_path))
    st.PATH = state_path
    history.PATH = history_path
    previous = st.load()
    gates = (
        GateBoard.from_file(gates_path)
        if gates_path is not None and Path(gates_path).exists()
        else None
    )

    raw: list[dict] = []
    seen_operation_ids: set[str] = set()
    for pair, lifts in operations.items():
        operation = _operation_raw(pair, lifts, units, docs)
        if operation is None:
            continue
        operation_id = operation["operation_id"]
        if operation_id in seen_operation_ids:
            raise ValueError(f"Operation ID collision: {operation_id}")
        seen_operation_ids.add(operation_id)
        raw.append(operation)

    dimensionality = (
        dim_report(
            [row["grad"] for row in raw],
            [row["lock"] for row in raw],
            [row["adv"] for row in raw],
        )
        if len(raw) >= 3
        else {"ok": None}
    )
    lam = collinear.factor(dimensionality.get("max_abs_r", 0.0))
    grads = collinear.shrink([row["grad"] for row in raw], lam)
    locks = collinear.shrink([row["lock"] for row in raw], lam)
    advs = collinear.shrink([row["adv"] for row in raw], lam)

    run_id = history.new_run()
    traps: list[dict] = []
    degenerate_count = friction_nonzero = 0
    for index, row in enumerate(raw):
        langs = present(row["doc_ids"], docs)
        lang, mixed = dominant(row["doc_ids"], docs)
        idx = ti.index(grads[index], locks[index], row["bar"], advs[index])
        operation_id = row["operation_id"]
        # دروازه باید در همهٔ زبان‌های حاضر پاس شود — بستن سراسری، نه غالب
        if langs and gates:
            ready = set(row["vectors"])
            for language in langs:
                ready &= {
                    vector
                    for vector in row["vectors"]
                    if gates.product_ready(vector, language, strict=strict)
                }
        else:
            ready = set()
        level = evidence.level(row["doc_ids"], row["sources"], docs)
        construct, dismantle = history.effort(history.series(operation_id))
        record = previous.get(operation_id)
        if record is not None:
            if not isinstance(record, dict) or record.get("stage") not in LADDER:
                raise ValueError(f"Invalid saved stage for {operation_id}")
            stage, stage_source = record["stage"], "recorded"
        else:
            stage = initial(idx["ti_raw"], policy)
            stage_source = "initial"

        traps.append(
            {
                "run_id": run_id,
                "operation_id": operation_id,
                "edge_vectors": row["edge_vectors"],
                "vectors": sorted(row["vectors"]),
                "lang": lang,
                "langs": sorted(langs),
                "mixed_lang": mixed,
                "ready_vectors": sorted(ready),
                "gate_clean": bool(ready),
                "evidence": level,
                "telemetry": row["telemetry"].__dict__,
                "i_r": row["i_r"],
                "d_c": row["d_c"],
                **idx,
                "lift": row["lift"],
                "stage": stage,
                "stage_source": stage_source,
                "archetype": row["archetype"],
                "eta": hysteresis.estimate(construct, dismantle),
            }
        )
        degenerate_count += row["degenerate_telemetry"]
        friction_nonzero += bool(row["telemetry"].friction_events)

    report = {
        "run_id": run_id,
        "n_operations": len(traps),
        "stages": dict(Counter(trap["stage"] for trap in traps)),
        "stage_source": dict(Counter(trap["stage_source"] for trap in traps)),
        "archetypes": dict(
            Counter(trap["archetype"]["archetype"] or "none" for trap in traps)
        ),
        "evidence": dict(Counter(trap["evidence"] for trap in traps)),
        "gate_clean": sum(trap["gate_clean"] for trap in traps),
        "mixed_lang": sum(trap["mixed_lang"] for trap in traps),
        "multi_lang_ops": sum(1 for trap in traps if len(trap["langs"]) > 1),
        "no_lang": sum(1 for trap in traps if trap["lang"] is None),
        "mean_ti_raw": (
            round(statistics.mean(trap["ti_raw"] for trap in traps), 4)
            if traps
            else None
        ),
        "organic_dominant": sum(trap["organic_dominant"] for trap in traps),
        "degenerate_telemetry": degenerate_count,
        "friction_nonzero": friction_nonzero,
        "dimensionality": dimensionality,
        "shrink": round(lam, 3),
        "ledger": ledger.summary(str(ledger_path)),
        "proxy_notes": [
            "The current cascade output has no source ID; doc_id is used as a source proxy unless documents provide source.",
            "The current L3 schema has no antagonism-event rows; friction_events is zero.",
            "Eta uses append-only trap history construct/dismantle effort when enough pairs exist.",
        ],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as output:
        output.writelines(
            json.dumps(trap, ensure_ascii=False) + "\n" for trap in traps
        )
    history.append(run_id, traps)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"{len(traps)} عملیات | شواهد {report['evidence']} | "
        f"دروازه‌پاک {report['gate_clean']} | مختلط {report['mixed_lang']} | "
        f"انقباض {lam:.2f}"
    )
    if traps and degenerate_count == len(traps):
        print("هشدار: منبع یکتا برای چند سند ثبت شده — تلمتری مبدأ تباه است")
        if strict:
            return 1
    if gates and traps and report["gate_clean"] == 0:
        print("هشدار: هیچ برداری product_ready نیست — TI روی بردار تأییدنشده")
        if strict:
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run proxy L4 metrics over L3 edges and cascade units"
    )
    parser.add_argument("--edges", type=Path, default=Path("data/l3_edges.json"))
    parser.add_argument(
        "--cascade", type=Path, default=Path("data/l1_instances.jsonl")
    )
    parser.add_argument("--documents", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument("--report", type=Path, default=Path("reports/l4.json"))
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--state", type=Path, default=Path("data/trap_stages.json"))
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--gates", type=Path, default=Path("data/gates.json"))
    parser.add_argument(
        "--history", type=Path, default=Path("data/traps_history.jsonl")
    )
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(argv)
    return run(
        args.edges,
        args.cascade,
        args.output,
        args.report,
        args.ledger,
        args.state,
        args.config,
        args.documents,
        args.gates,
        args.history,
        args.strict,
    )


if __name__ == "__main__":
    sys.exit(main())
