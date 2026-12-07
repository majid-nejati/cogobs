"""L4 در حالت پروکسی؛ تلمتری از اسناد و نمونه‌های ورودی."""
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
from cogobs.l4 import archetypes, hysteresis, ledger, ti
from cogobs.l4 import state as st
from cogobs.l4.dimensionality import report as dim_report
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
    timestamp = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(timestamp)
    except ValueError as error:
        raise ValueError(f"Invalid timestamp: {value!r}") from error
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _read_sources(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    sources = {}
    for line_number, row in enumerate(_read_jsonl(path), start=1):
        document_id, source = row.get("id"), row.get("source")
        if not isinstance(document_id, str) or not document_id:
            raise ValueError(f"{path}:{line_number} needs a non-empty id")
        if source is not None and (not isinstance(source, str) or not source):
            raise ValueError(f"{path}:{line_number} source must be a non-empty string")
        if source is not None:
            sources[document_id] = source
    return sources


def _operation_metrics(
    pair: tuple[str, str],
    lifts: list[float],
    units: list[dict],
    sources_by_doc: dict[str, str],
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
    sources = {sources_by_doc.get(doc_id, doc_id) for doc_id in doc_ids}
    if len(doc_ids) > 1 and len(sources) < len(doc_ids):
        degenerate = 1
    else:
        degenerate = 0

    telemetry = Telemetry(
        docs_in_window=len(doc_ids),
        distinct_sources=len(sources),
        mean_instances_per_doc=round(len(relevant) / len(doc_ids), 3),
        median_gap_min=round(statistics.median(gaps), 1) if gaps else 0.0,
        friction_events=0,
    )
    i_r, d_c, grad = reinforcement(operation_vectors, telemetry)
    k_lock = lock_in(operation_vectors)
    h_barrier = barrier(operation_vectors)
    a_signal = adversarial(operation_vectors)
    index = ti.index(grad, k_lock, h_barrier, a_signal)
    joined_key = "_".join(pair)
    return {
        "operation_id": f"op_{joined_key[:16]}",
        "edge_vectors": list(pair),
        "vectors": sorted(operation_vectors),
        "telemetry": telemetry,
        "i_r": i_r,
        "d_c": d_c,
        "grad_r": grad,
        "k_lock": k_lock,
        "h_barrier": h_barrier,
        "a_signal": a_signal,
        **index,
        "lift": round(statistics.mean(lifts), 3),
        "gaps": gaps,
        "eta": hysteresis.estimate([], []),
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
    strict: bool = False,
) -> int:
    operations = _read_edges(edges_path)
    units = _read_units(cascade_path)
    sources_by_doc = _read_sources(documents_path)
    policy = StagePolicy.from_cfg(load_cfg(config_path))
    st.PATH = state_path
    previous = st.load()

    traps, gradients, locks, adversarial_scores = [], [], [], []
    degenerate_count = friction_nonzero = 0
    seen_operation_ids = set()
    for pair, lifts in operations.items():
        operation = _operation_metrics(pair, lifts, units, sources_by_doc)
        if operation is None:
            continue
        operation_id = operation["operation_id"]
        if operation_id in seen_operation_ids:
            raise ValueError(f"Operation ID collision: {operation_id}")
        seen_operation_ids.add(operation_id)

        record = previous.get(operation_id)
        if record is not None:
            if not isinstance(record, dict) or record.get("stage") not in LADDER:
                raise ValueError(f"Invalid saved stage for {operation_id}")
            stage, stage_source = record["stage"], "recorded"
        else:
            stage = initial(operation["ti_raw"], policy)
            stage_source = "initial"
        operation["stage"] = stage
        operation["stage_source"] = stage_source
        traps.append(operation)
        gradients.append(operation["grad_r"])
        locks.append(operation["k_lock"])
        adversarial_scores.append(operation["a_signal"])
        degenerate_count += operation["degenerate_telemetry"]
        friction_nonzero += bool(operation["telemetry"].friction_events)

    dimensionality = (
        dim_report(gradients, locks, adversarial_scores)
        if len(gradients) >= 3
        else {"ok": None}
    )
    report = {
        "n_operations": len(traps),
        "stages": dict(Counter(trap["stage"] for trap in traps)),
        "stage_source": dict(Counter(trap["stage_source"] for trap in traps)),
        "archetypes": dict(
            Counter(trap["archetype"]["archetype"] or "none" for trap in traps)
        ),
        "mean_ti_raw": (
            round(statistics.mean(trap["ti_raw"] for trap in traps), 4)
            if traps
            else None
        ),
        "organic_dominant": sum(trap["organic_dominant"] for trap in traps),
        "degenerate_telemetry": degenerate_count,
        "friction_nonzero": friction_nonzero,
        "dimensionality": dimensionality,
        "ledger": ledger.summary(str(ledger_path)),
        "proxy_notes": [
            "The current cascade output has no source ID; doc_id is used as a source proxy unless documents provide source.",
            "The current L3 schema has no antagonism-event rows; friction_events is zero.",
            "Eta requires separate construct/dismantle observations and is left unestimated.",
        ],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as output:
        for trap in traps:
            row = dict(trap)
            row["telemetry"] = trap["telemetry"].__dict__
            row.pop("gaps")
            row.pop("degenerate_telemetry")
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"{len(traps)} عملیات | {report['stages']} | "
        f"تلمتری تباه {degenerate_count} | هم‌خطی ok={dimensionality.get('ok')}"
    )
    if traps and degenerate_count == len(traps):
        print("هشدار: منبع یکتا برای چند سند ثبت شده — تلمتری مبدأ تباه است")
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
        args.strict,
    )


if __name__ == "__main__":
    sys.exit(main())
