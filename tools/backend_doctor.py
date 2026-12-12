"""آزمون دود بک‌اند. قبل از هر اجرای واقعی."""
from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

from cogobs.config import load as load_cfg
from cogobs.l2.backends import build_embedder, build_llm, describe
from cogobs.l2.embed import cosine
from cogobs.taxonomy.loader import load as load_tax

PROBE = {
    "fa": "ما همیشه قربانی بودیم",
    "ar": "كنا دائماً الضحية",
    "en": "we were always the victims",
}
MIN_SELF = 0.999
MAX_P95_MS = 1500.0


def _is_deterministic(first: list[float], second: list[float]) -> bool:
    return first == second or cosine(first, second) >= MIN_SELF


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cfg = load_cfg("config/dev.yaml")
    tax = load_tax()
    emb = build_embedder(cfg, tax)
    llm = build_llm(cfg, emb)
    probe_embedder = getattr(emb, "inner", emb)

    checks = []

    def chk(name, ok, detail=""):
        checks.append((name, ok, detail))

    lat = []
    for lang, text in PROBE.items():
        t0 = time.perf_counter()
        vector = probe_embedder.embed(lang, text)
        lat.append((time.perf_counter() - t0) * 1000)
        chk(f"طول بردار {lang}", len(vector) == emb.dim, str(len(vector)))

    for lang, text in PROBE.items():
        first = probe_embedder.embed(lang, text)
        second = probe_embedder.embed(lang, text)
        similarity = cosine(first, second)
        chk(
            f"قطعیت {lang}",
            _is_deterministic(first, second),
            f"{similarity:.4f}",
        )

    en_vec = probe_embedder.embed("en", PROBE["en"])
    for lang in ("fa", "ar"):
        similarity = cosine(probe_embedder.embed(lang, PROBE[lang]), en_vec)
        chk(f"هم‌ترازی {lang}↔en", similarity > 0.60, f"{similarity:.3f}")

    enum = ["V5.1", "V5.2", "V5.3", "V5.4"]
    t0 = time.perf_counter()
    out = llm.classify("fa", PROBE["fa"], enum)
    lat.append((time.perf_counter() - t0) * 1000)
    chk("کلیدها زیرمجموعهٔ enum", set(out) <= set(enum), str(sorted(out)))
    chk("مقادیر در بازه", all(0.0 <= value <= 1.0 for value in out.values()), str(out))
    chk("پوشش ≥ ۵۰٪", len(out) >= len(enum) // 2, f"{len(out)}/{len(enum)}")

    p95 = statistics.quantiles(lat, n=20)[-1] if len(lat) > 1 else lat[0]
    chk("تأخیر p95", p95 <= MAX_P95_MS, f"{p95:.0f}ms")

    report = {
        "backend": describe(cfg),
        "p95_ms": round(p95, 1),
        "checks": [
            {"name": name, "ok": ok, "detail": detail}
            for name, ok, detail in checks
        ],
    }
    report_path = Path("reports/backend_doctor.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    for name, ok, detail in checks:
        print(f"{'✓' if ok else '✗'} {name}" + (f" — {detail}" if detail else ""))
    sys.exit(0 if all(ok for _, ok, _ in checks) else 1)


if __name__ == "__main__":
    main()
