"""مصنوع محصول. هر ادعا زنجیرهٔ شواهد خودش را حمل می‌کند."""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

BANNER = "فرضیهٔ تحلیلی، نه ادعای اثبات‌شده"
BANNER_PROVISIONAL = "نگاشت فرایند هدف بازبینی نشده — U(P|V) موقتی است"
REQUIRED = {
    "map": "E1",
    "profile": "E1",
    "influence": "E2",
    "protection": "E3",
    "autonomy": "E4",
}
MIN_OPS_PER_CLAIM = 2


@dataclass
class Claim:
    claim_id: str
    text: str
    archetype: str
    vectors: list[str]
    operation_ids: list[str]
    evidence: str
    gate_clean: bool
    blocked_by: str | None = None


@dataclass
class Product:
    product_id: str
    kind: str
    langs: list[str]
    min_evidence: str
    status: str = "blocked"
    stopped_at: str | None = None
    claims: list[Claim] = field(default_factory=list)
    provenance: dict = field(default_factory=dict)
    generated_at: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds")
    )
    provisional: bool = True

    def as_dict(self) -> dict:
        banner = BANNER + (
            "\n" + BANNER_PROVISIONAL if self.provisional else ""
        )
        return {**asdict(self), "banner": banner}


def new_id(kind: str) -> str:
    return f"{kind}_" + uuid.uuid4().hex[:10]


def digest(path: str | Path) -> str:
    data = Path(path).read_bytes()
    return hashlib.sha256(data).hexdigest()[:16]


def evaluate(product: Product) -> Product:
    """وضعیت را از ادعاها مشتق می‌کند. هیچ ادعایی نباید بی‌شاهد بماند."""
    if not product.claims:
        product.status, product.stopped_at = "blocked", "هیچ ادعای واجدی نیست"
        return product
    if product.kind not in REQUIRED:
        raise ValueError(f"Unknown product kind: {product.kind!r}")
    required = REQUIRED[product.kind]
    weak = [
        claim
        for claim in product.claims
        if claim.blocked_by or _rank(claim.evidence) < _rank(required)
    ]
    if weak:
        product.status = "partial"
        product.stopped_at = f"{len(weak)} ادعا زیر {required}"
    else:
        product.status = "published"
        product.stopped_at = None
    return product


def _rank(level: str) -> int:
    return {"none": 0, "E0": 1, "E1": 2, "E2": 3}.get(level, 0)
