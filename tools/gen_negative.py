import json

from cogobs.l2.negatives import generate

rows = generate(60)
with open("data/documents_negatives.jsonl", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"{len(rows)} سند منفی")
