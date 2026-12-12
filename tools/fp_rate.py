"""نرخ مثبت کاذب روی پیکرهٔ منفی."""
import json
from collections import Counter

rows = [json.loads(l) for l in open("reports/cascade.jsonl", encoding="utf-8")]
neg = [r for r in rows if r["item_id"].startswith("neg_")]
if not neg:
    raise SystemExit("پیکرهٔ منفی در خروجی نیست")

fp = [r for r in neg if r["accepted"]]
by_fam = Counter()
for r in fp:
    for v in r["accepted"]:
        by_fam[v.split(".")[0]] += 1

rep = {
    "n_negative": len(neg),
    "n_flagged": len(fp),
    "fp_rate": round(len(fp) / len(neg), 3),
    "by_family": dict(by_fam),
    "abstention_rate": round(sum(r["abstained"] for r in neg) / len(neg), 3),
}
json.dump(
    rep,
    open("reports/fp_rate.json", "w", encoding="utf-8"),
    ensure_ascii=False,
    indent=2,
)
print(f"{len(fp)}/{len(neg)} = {rep['fp_rate']:.0%} | خانواده‌ها {rep['by_family']}")
