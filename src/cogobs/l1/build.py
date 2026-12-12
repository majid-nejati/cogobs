"""ساخت واحد/گونه/نمونه از متن، تصویر و صدا. نسخه: 3"""
from __future__ import annotations

import hashlib

from .audio.extract import process as audio_process
from .dedupe import Deduper
from .extract import claims
from .image.extract import process as image_process
from .image.templates import Library
from .media import entries
from .simhash import simhash


def _uid(text: str) -> str:
    return "u_" + hashlib.sha1(text.encode()).hexdigest()[:12]


def build(documents: list[dict], media: dict | None = None,
          lib: Library | None = None) -> dict:
    ded = Deduper()
    media = entries(media or {})
    lib = lib or Library()
    units: dict[str, dict] = {}
    instances: list[dict] = []
    assets: list[dict] = []

    def add(text: str, doc: dict, source: str) -> None:
        h = simhash(doc["lang"], text)
        uid = ded.find(h)
        if uid is None:
            uid = _uid(text)
            ded.add(h, uid)
            units[uid] = {"unit_id": uid, "canonical": text, "lang": doc["lang"],
                          "formulaic": any(c["formulaic"]
                                           for c in claims(doc["lang"], text)),
                          "first_seen": doc["published_at"], "n": 0,
                          "source": source}
        units[uid]["n"] += 1
        instances.append({"unit_id": uid, "document_id": doc["id"],
                          "lang": doc["lang"], "seen_at": doc["published_at"],
                          "source": source})

    for d in sorted(documents, key=lambda x: (x["published_at"], x["id"])):
        for c in claims(d["lang"], d["body"]):
            add(c["text"], d, "text")
        for m in media.get(d["id"], []):
            if m["kind"] == "image":
                r = image_process(m["path"], d["lang"], lib)
                extra = {"ocr": r["ocr"], "template": r["template"]}
            else:
                r = audio_process(m["path"], d["lang"])
                extra = {"asr": r["asr"]}
            assets.append({"document_id": d["id"], "kind": m["kind"],
                           "path": m["path"], "usable": r["usable"],
                           "quality": r["quality"], **extra})
            if r["usable"]:
                for c in r["claims"]:
                    add(c["text"], d, m["kind"])

    return {"units": list(units.values()), "instances": instances,
            "assets": assets}
