"""Run proxy L4 metrics over current L3 edges and cascade predictions."""
from __future__ import annotations

import argparse
import json
import math
import statistics
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l4 import archetypes, hysteresis, ledger, ti
from cogobs.l4 import state as st
from cogobs.l4.dimensionality import report as dim_report
from cogobs.l4.stages import StagePolicy, advance, initial
from cogobs.l4.tuple import Telemetry, adversarial, barrier, lock_in, reinforcement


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


def _read_edges(path: Path) -> list[tuple[str, str, float]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list):
        raise TypeError(f"{path} must contain a JSON array of L3 edges")
    lifts = {}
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
        pair = tuple(sorted((source, target)))
        # run_l3 emits windows in order; keep the latest lift for each pair.
        lifts[pair] = float(lift)
    return [(left, right, lifts[(left, right)]) for left, right in sorted(lifts)]


def _vectors(row: dict, path: Path, line_number: int) -> set[str]:
    if "vectors" not in row:
        raise ValueError(f"{path}:{line_number} is missing vectors")
    value = row["vectors"]
    if not isinstance(value, (list, tuple, set)) or any(
        not isinstance(vector, str) or not vector for vector in value
    ):
        raise ValueError(f"{path}:{line_number} vectors must be string IDs")
    return set(value)


def _timestamp(value: object, path: Path, line_number: int) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path}:{line_number} timestamp must be a non-empty string")
    timestamp_text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(timestamp_text)
    except ValueError as error:
        raise ValueError(f"{path}:{line_number} has invalid timestamp {value!r}") from error
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _load_predictions(path: Path) -> list[dict]:
    predictions = []
    seen_ids = set()
    for line_number, row in enumerate(_read_jsonl(path), start=1):
        item_id = row.get("id", row.get("item_id"))
        doc_id = row.get("doc_id", item_id)
        if not isinstance(item_id, str) or not item_id:
            raise ValueError(f"{path}:{line_number} needs a non-empty id or item_id")
        if not isinstance(doc_id, str) or not doc_id:
            raise ValueError(f"{path}:{line_number} needs a non-empty doc_id")
        if item_id in seen_ids:
            raise ValueError(f"{path}:{line_number} duplicates item ID {item_id}")
        seen_ids.add(item_id)
        predictions.append(
            {
                "id": item_id,
                "doc_id": doc_id,
                "vectors": _vectors(row, path, line_number),
                "timestamp": _timestamp(row.get("timestamp"), path, line_number),
            }
        )
    return predictions


def _operation_metrics(
    pair: tuple[str, str], lift: float, predictions: list[dict]
) -> dict:
    doc_vectors: dict[str, set[str]] = defaultdict(set)
    for row in predictions:
        doc_vectors[row["doc_id"]].update(row["vectors"])

    operation_docs = {
        doc_id
        for doc_id, vectors in doc_vectors.items()
        if set(pair).issubset(vectors)
    }
    operation_vectors = set(pair)
    for doc_id in operation_docs:
        operation_vectors.update(doc_vectors[doc_id])
    relevant = [
        row
        for row in predictions
        if row["doc_id"] in operation_docs and row["vectors"] & operation_vectors
    ]
    timestamps = sorted(
        row["timestamp"] for row in relevant if row["timestamp"] is not None
    )
    gaps = [
        (later - earlier).total_seconds() / 60
        for earlier, later in pairwise(timestamps)
    ]
    telemetry = Telemetry(
        docs_in_window=len(operation_docs),
        distinct_sources=len(operation_docs),
        mean_instances_per_doc=len(relevant) / max(1, len(operation_docs)),
        median_gap_min=statistics.median(gaps) if gaps else 0.0,
        friction_events=0,
    )
    i_r, d_c, grad = reinforcement(operation_vectors, telemetry)
    k_lock, h_barrier, a_signal = (
        lock_in(operation_vectors),
        barrier(operation_vectors),
        adversarial(operation_vectors),
    )
    index = ti.index(grad, k_lock, h_barrier, a_signal)
    return {
        "operation_id": f"op_{pair[0]}_{pair[1]}",
        "edge_vectors": list(pair),
        "vectors": sorted(operation_vectors),
        "lift": lift,
        "telemetry": asdict(telemetry),
        "i_r": i_r,
        "d_c": d_c,
        **index,
        "stage": ti.stage(index["ti_raw"]),
        "archetype": archetypes.match(operation_vectors),
        "eta": hysteresis.estimate([], []),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run proxy L4 metrics over L3 edges and cascade predictions"
    )
    parser.add_argument("--edges", type=Path, default=Path("data/l3_edges.json"))
    parser.add_argument(
        "--cascade", type=Path, default=Path("data/l1_instances.jsonl")
    )
    parser.add_argument("--output", type=Path, default=Path("data/traps.jsonl"))
    parser.add_argument("--report", type=Path, default=Path("reports/l4.json"))
    parser.add_argument(
        "--ledger", type=Path, default=Path("data/prediction_ledger.jsonl")
    )
    parser.add_argument("--state", type=Path, default=Path("data/trap_stages.json"))
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument(
        "--defer-stage-save",
        action="store_true",
        help="calculate stages but leave state persistence to trap_stages.py",
    )
    args = parser.parse_args()

    edges = _read_edges(args.edges)
    predictions = _load_predictions(args.cascade)
    traps = [
        _operation_metrics((left, right), lift, predictions)
        for left, right, lift in edges
    ]
    policy = StagePolicy.from_cfg(load_cfg(args.config))
    st.PATH = args.state
    previous = st.load()
    current = {}
    for trap in traps:
        operation_id, ti_value = trap["operation_id"], trap["ti_raw"]
        record = previous.get(operation_id)
        if record is None:
            stage, up, down, reason = initial(ti_value, policy), 0, 0, "مقدار اولیه"
        else:
            if not isinstance(record, dict):
                raise TypeError(f"Invalid saved stage state for {operation_id}")
            stage, up, down, reason = advance(
                record["stage"],
                ti_value,
                record["up"],
                record["down"],
                policy,
            )
        trap["stage"] = stage
        current[operation_id] = {
            "stage": stage,
            "up": up,
            "down": down,
            "ti": ti_value,
            "reason": reason,
        }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as output:
        for trap in traps:
            output.write(json.dumps(trap, ensure_ascii=False) + "\n")
    if not args.defer_stage_save:
        st.save(current)

    gradients = [trap["grad_r"] for trap in traps]
    locks = [lock_in(set(trap["vectors"])) for trap in traps]
    adversarial_scores = [trap["a_signal"] for trap in traps]
    dimensionality = (
        dim_report(gradients, locks, adversarial_scores)
        if len(traps) >= 3
        else {"ok": None}
    )
    report = {
        "n_operations": len(traps),
        "stages": dict(Counter(trap["stage"] for trap in traps)),
        "archetypes": dict(
            Counter(
                trap["archetype"]["archetype"] or "none"
                for trap in traps
            )
        ),
        "mean_ti_raw": (
            round(statistics.mean(trap["ti_raw"] for trap in traps), 4)
            if traps
            else None
        ),
        "organic_dominant": sum(trap["organic_dominant"] for trap in traps),
        "dimensionality": dimensionality,
        "ledger": ledger.summary(str(args.ledger)),
        "proxy_notes": [
            "distinct_sources uses unique doc_id because the current inputs have no source ID.",
            "friction_events is zero because the current inputs contain no friction telemetry.",
            "operation vectors include the vectors observed in documents supporting each L3 edge.",
            "eta hysteresis is unavailable until separate construct/dismantle observations are supplied.",
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"{len(traps)} عملیات | {report['stages']} | "
        f"هم‌خطی ok={dimensionality.get('ok')}"
    )
    for trap in traps[:5]:
        print(
            f"  {trap['operation_id']} ti={trap['ti_raw']} "
            f"geo={trap['ti_geo']} organic={trap['ti_organic']} "
            f"→ {trap['stage']}"
        )


if __name__ == "__main__":
    main()
