"""L4 در حالت پروکسی. تلمتری از اسناد و نمونه‌های واقعی، نه هاردکد."""
from __future__ import annotations

import json
import os
import statistics
import sys
from collections import Counter
from datetime import datetime

from cogobs.config import load as load_cfg
from cogobs.l4 import archetypes, hysteresis, ledger, ti
from cogobs.l4.dimensionality import report as dim_report
from cogobs.l4.stages import StagePolicy, initial
from cogobs.l4 import state as st
from cogobs.l4.tuple import Telemetry, adversarial, barrier, lock_in, reinforcement

MIN_UNITS_PER_OP = 2
LEDGER = "data/prediction_ledger.jsonl"


def parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


edges = [json.loads(l) for l in open("data/l3_edges.jsonl", encoding="utf-8")]
inst = [json.loads(l) for l in open("data/l1_instances.jsonl", encoding="utf-8")]
docs = {d["id"]: d for d in
        map(json.loads, open("data/documents_synth.jsonl", encoding="utf-8"))}
cas = {r["item_id"]: r for r in
       map(json.loads, open("reports/cascade.jsonl", encoding="utf-8"))}

vec_of: dict[str, list[str]] = {}
for i in inst:
    acc = cas.get(i["document_id"], {}).get("accepted", [])
    if acc:
        vec_of.setdefault(i["unit_id"], []).extend(acc)
vec_of = {u: [v for v, _ in Counter(vs).most_common(2)] for u, vs in vec_of.items()}

inst_by_unit: dict[str, list[dict]] = {}
for i in inst:
    inst_by_unit.setdefault(i["unit_id"], []).append(i)

antagonism = Counter()
for e in edges:
    if e["kind"] == "antagonism":
        antagonism[e["a"]] += 1
        antagonism[e["b"]] += 1

ops: dict[tuple, dict] = {}
for e in edges:
    if e["kind"] != "synergy":
        continue
    key = tuple(sorted((e["a"], e["b"])))
    o = ops.setdefault(key, {"vecs": set(), "lifts": []})
    o["vecs"].update(vec_of.get(e["a"], []) + vec_of.get(e["b"], []))
    o["lifts"].append(e["lift"])

p = StagePolicy.from_cfg(load_cfg("config/dev.yaml"))
prev = st.load()
traps, g, l_, a_, degenerate = [], [], [], 0

for key, o in ops.items():
    rows = [i for u in key for i in inst_by_unit.get(u, [])]
    doc_ids = {i["document_id"] for i in rows}
    sources = {docs[d]["source"] for d in doc_ids if d in docs}
    if len(doc_ids) == len(sources):
        degenerate += 1
    ts = sorted(parse(i["seen_at"]) for i in rows)
    gaps = [(b - a).total_seconds() / 60 for a, b in zip(ts, ts[1:])]

    t = Telemetry(
        docs_in_window=len(doc_ids),
        distinct_sources=len(sources),
        mean_instances_per_doc=round(len(rows) / max(1, len(doc_ids)), 3),
        median_gap_min=round(statistics.median(gaps), 1) if gaps else 0.0,
        friction_events=sum(antagonism.get(u, 0) for u in key),
    )

    i_r, d_c, grad = reinforcement(o["vecs"], t)
    k, h, a = lock_in(o["vecs"]), barrier(o["vecs"]), adversarial(o["vecs"])
    idx = ti.index(grad, k, h, a)
    g.append(grad); l_.append(k); a_.append(a)

    op_id = "op_" + "_".join(key)[:16]
    rec = prev.get(op_id)
    traps.append({
        "operation_id": op_id, "units": list(key),
        "vectors": sorted(o["vecs"]), "telemetry": t.__dict__,
        "i_r": i_r, "d_c": d_c, **idx,
        "lift": round(statistics.mean(o["lifts"]), 3),
        "stage": rec["stage"] if rec else initial(idx["ti_raw"], p),
        "stage_source": "recorded" if rec else "initial",
        "archetype": archetypes.match(o["vecs"]),
        "eta": hysteresis.estimate(gaps, gaps),
    })

os.makedirs("reports", exist_ok=True)
with open("data/traps.jsonl", "w", encoding="utf-8") as f:
    for t in traps:
        f.write(json.dumps(t, ensure_ascii=False) + "\n")

dim = dim_report(g, l_, a_) if len(g) >= 3 else {"ok": None}
rep = {"n_operations": len(traps),
       "stages": dict(Counter(t["stage"] for t in traps)),
       "stage_source": dict(Counter(t["stage_source"] for t in traps)),
       "archetypes": dict(Counter(t["archetype"]["archetype"] or "none" for t in traps)),
       "mean_ti_raw": round(statistics.mean([t["ti_raw"] for t in traps]), 4) if traps else None,
       "organic_dominant": sum(t["organic_dominant"] for t in traps),
       "degenerate_telemetry": degenerate,
       "friction_nonzero": sum(1 for t in traps if t["telemetry"]["friction_events"]),
       "dimensionality": dim, "ledger": ledger.summary(LEDGER)}
json.dump(rep, open("reports/l4.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

print(f"{len(traps)} عملیات | {rep['stages']} | تلمتری تباه {degenerate} | "
      f"هم‌خطی ok={dim.get('ok')}")
if traps and degenerate == len(traps):
    print("هشدار: هر سند منبع یکتا دارد — distinct_sources تزئینی است")
    if "--strict" in sys.argv:
        sys.exit(1)
