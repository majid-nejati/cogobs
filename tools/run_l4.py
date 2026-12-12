"""L4 در حالت پروکسی. تاریخ‌دار، با دروازه و اصلاح هم‌خطی."""
from __future__ import annotations

import json
import os
import statistics
import sys
from collections import Counter
from datetime import datetime
from itertools import pairwise

from cogobs.config import load as load_cfg
from cogobs.l4 import archetypes, collinear, evidence, history, ledger, ti
from cogobs.l4 import state as st
from cogobs.l4.dimensionality import report as dim_report
from cogobs.l4.lang import dominant
from cogobs.l4.stages import StagePolicy, initial
from cogobs.l4.tuple import Telemetry, adversarial, barrier, lock_in, reinforcement

MIN_UNITS_PER_OP = 2
LEDGER = "data/prediction_ledger.jsonl"


def parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def _read_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


edges = _read_jsonl("data/l3_edges.jsonl")
inst = _read_jsonl("data/l1_instances.jsonl")
docs = {document["id"]: document for document in _read_jsonl("data/documents_synth.jsonl")}
cas = {row["item_id"]: row for row in _read_jsonl("reports/cascade.jsonl")}
gates = {}
if os.path.exists("data/gates.json"):
    from cogobs.l2.gates import GateBoard

    gates = GateBoard.from_file("data/gates.json")

vec_of: dict[str, list[str]] = {}
for instance in inst:
    accepted = cas.get(instance["document_id"], {}).get("accepted", [])
    if accepted:
        vec_of.setdefault(instance["unit_id"], []).extend(accepted)
vec_of = {
    unit: [vector for vector, _ in Counter(vectors).most_common(2)]
    for unit, vectors in vec_of.items()
}

inst_by_unit: dict[str, list[dict]] = {}
for instance in inst:
    inst_by_unit.setdefault(instance["unit_id"], []).append(instance)

antagonism = Counter()
for edge in edges:
    if edge["kind"] == "antagonism":
        antagonism[edge["a"]] += 1
        antagonism[edge["b"]] += 1

ops: dict[tuple, dict] = {}
for edge in edges:
    if edge["kind"] != "synergy":
        continue
    key = tuple(sorted((edge["a"], edge["b"])))
    operation = ops.setdefault(key, {"vecs": set(), "lifts": []})
    operation["vecs"].update(vec_of.get(edge["a"], []) + vec_of.get(edge["b"], []))
    operation["lifts"].append(edge["lift"])

# پاس ۱: مؤلفه‌های خام
raw = []
for key, operation in ops.items():
    rows = [instance for unit in key for instance in inst_by_unit.get(unit, [])]
    doc_ids = {instance["document_id"] for instance in rows}
    sources = {docs[doc_id]["source"] for doc_id in doc_ids if doc_id in docs}
    timestamps = sorted(parse(instance["seen_at"]) for instance in rows)
    gaps = [
        (later - earlier).total_seconds() / 60
        for earlier, later in pairwise(timestamps)
    ]
    telemetry = Telemetry(
        len(doc_ids),
        len(sources),
        round(len(rows) / max(1, len(doc_ids)), 3),
        round(statistics.median(gaps), 1) if gaps else 0.0,
        sum(antagonism.get(unit, 0) for unit in key),
    )
    i_r, d_c, grad = reinforcement(operation["vecs"], telemetry)
    raw.append(
        {
            "key": key,
            "vecs": operation["vecs"],
            "lifts": operation["lifts"],
            "tel": telemetry,
            "doc_ids": doc_ids,
            "sources": sources,
            "i_r": i_r,
            "d_c": d_c,
            "grad": grad,
            "lock": lock_in(operation["vecs"]),
            "bar": barrier(operation["vecs"]),
            "adv": adversarial(operation["vecs"]),
        }
    )

dim = (
    dim_report(
        [row["grad"] for row in raw],
        [row["lock"] for row in raw],
        [row["adv"] for row in raw],
    )
    if len(raw) >= 3
    else {"ok": None}
)
lam = collinear.factor(dim.get("max_abs_r", 0.0))
grads = collinear.shrink([row["grad"] for row in raw], lam)
locks = collinear.shrink([row["lock"] for row in raw], lam)
advs = collinear.shrink([row["adv"] for row in raw], lam)

policy = StagePolicy.from_cfg(load_cfg("config/dev.yaml"))
prev = st.load()
run_id = history.new_run()
traps = []

# پاس ۲: TI، دروازه، شواهد
for index, row in enumerate(raw):
    lang, mixed = dominant(row["doc_ids"], docs)
    idx = ti.index(grads[index], locks[index], row["bar"], advs[index])
    op_id = "op_" + "_".join(row["key"])[:16]
    ready = [
        vector
        for vector in row["vecs"]
        if lang and gates and gates.product_ready(vector, lang)
    ]
    level = evidence.level(row["doc_ids"], row["sources"], docs)
    record = prev.get(op_id)
    traps.append(
        {
            "run_id": run_id,
            "operation_id": op_id,
            "units": list(row["key"]),
            "vectors": sorted(row["vecs"]),
            "lang": lang,
            "mixed_lang": mixed,
            "ready_vectors": sorted(ready),
            "gate_clean": bool(ready),
            "evidence": level,
            "telemetry": row["tel"].__dict__,
            "i_r": row["i_r"],
            "d_c": row["d_c"],
            **idx,
            "lift": round(statistics.mean(row["lifts"]), 3),
            "stage": record["stage"] if record else initial(idx["ti_raw"], policy),
            "stage_source": "recorded" if record else "initial",
            "archetype": archetypes.match(row["vecs"]),
            "eta": history.effort(history.series(op_id)),
        }
    )

os.makedirs("reports", exist_ok=True)
with open("data/traps.jsonl", "w", encoding="utf-8") as output:
    output.writelines(
        json.dumps(trap, ensure_ascii=False) + "\n" for trap in traps
    )
history.append(run_id, traps)

report = {
    "run_id": run_id,
    "n_operations": len(traps),
    "stages": dict(Counter(trap["stage"] for trap in traps)),
    "evidence": dict(Counter(trap["evidence"] for trap in traps)),
    "gate_clean": sum(trap["gate_clean"] for trap in traps),
    "mixed_lang": sum(trap["mixed_lang"] for trap in traps),
    "no_lang": sum(1 for trap in traps if trap["lang"] is None),
    "organic_dominant": sum(trap["organic_dominant"] for trap in traps),
    "dimensionality": dim,
    "shrink": round(lam, 3),
    "mean_ti_raw": (
        round(statistics.mean([trap["ti_raw"] for trap in traps]), 4)
        if traps
        else None
    ),
    "ledger": ledger.summary(LEDGER),
}
with open("reports/l4.json", "w", encoding="utf-8") as output:
    json.dump(report, output, ensure_ascii=False, indent=2)

print(
    f"{len(traps)} عملیات | شواهد {report['evidence']} | "
    f"دروازه‌پاک {report['gate_clean']} | مختلط {report['mixed_lang']} | "
    f"انقباض {lam:.2f}"
)
if gates and traps and report["gate_clean"] == 0:
    print("هشدار: هیچ برداری product_ready نیست — TI روی بردار تأییدنشده")
    if "--strict" in sys.argv:
        sys.exit(1)
