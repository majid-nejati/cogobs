"""کتابخانهٔ قالب بصری با بندبندی pHash."""
from __future__ import annotations

import json
from pathlib import Path

from .phash import BITS, hamming

BAND = 16
BANDS = BITS // BAND
NEAR = 8
PATH = Path("data/image_templates.json")


class Library:
    def __init__(self, threshold: int = NEAR):
        self.threshold = threshold
        self._b: dict[tuple[int, int], list[tuple[int, str]]] = {}
        self.labels: dict[str, str] = {}

    def add(self, fingerprint: int, template_id: str, label: str = "") -> None:
        self.labels[template_id] = label
        for band in range(BANDS):
            key = (band, (fingerprint >> (band * BAND)) & 0xFFFF)
            self._b.setdefault(key, []).append((fingerprint, template_id))

    def match(self, fingerprint: int) -> dict:
        best: str | None = None
        dist = 999
        for band in range(BANDS):
            key = (band, (fingerprint >> (band * BAND)) & 0xFFFF)
            for other, template_id in self._b.get(key, ()):
                distance = hamming(fingerprint, other)
                if distance < dist:
                    best, dist = template_id, distance
        if best is None or dist > self.threshold:
            return {"template_id": None, "distance": None, "label": None}
        return {
            "template_id": best,
            "distance": dist,
            "label": self.labels.get(best, ""),
        }

    def save(self, path: Path = PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        templates = []
        for template_id, label in self.labels.items():
            fingerprint = next(
                hash_value
                for entries in self._b.values()
                for hash_value, entry_id in entries
                if entry_id == template_id
            )
            templates.append(
                {
                    "template_id": template_id,
                    "label": label,
                    "phash": fingerprint,
                }
            )
        path.write_text(
            json.dumps(
                {"threshold": self.threshold, "templates": templates},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: Path = PATH) -> Library:
        library = cls()
        if not path.exists():
            return library
        raw = json.loads(path.read_text(encoding="utf-8"))
        library.threshold = raw.get("threshold", NEAR)
        for template in raw.get("templates", []):
            library.add(
                template["phash"],
                template["template_id"],
                template.get("label", ""),
            )
        return library
