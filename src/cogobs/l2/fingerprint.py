"""اثر انگشت بک‌اند. تغییر مدل، پیکره و کش قبلی را بی‌اعتبار می‌کند."""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

PATH = Path("data/backend_fingerprint.json")


def compute(cfg: dict, embed_model: str = "", llm_model: str = "") -> str:
    backend = cfg["backend"]
    raw = "|".join(
        [
            backend["embedder"],
            str(backend["embed_dim"]),
            backend["embed_url"],
            embed_model,
            backend["llm"],
            backend["llm_url"],
            llm_model,
        ]
    )
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def write(cfg: dict, embed_model: str, llm_model: str) -> str:
    fingerprint = compute(cfg, embed_model, llm_model)
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(
        json.dumps(
            {
                "fingerprint": fingerprint,
                "embed_model": embed_model,
                "llm_model": llm_model,
                "at": datetime.now(UTC).isoformat(timespec="seconds"),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return fingerprint


def read() -> dict | None:
    return json.loads(PATH.read_text(encoding="utf-8")) if PATH.exists() else None


def mismatch(cfg: dict, embed_model: str, llm_model: str) -> str | None:
    previous = read()
    if previous is None:
        return None
    if previous["fingerprint"] != compute(cfg, embed_model, llm_model):
        return (
            f"بک‌اند از {previous['embed_model']}/{previous['llm_model']} عوض شده"
        )
    return None
