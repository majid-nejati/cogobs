"""قرارداد پرامپت. نسخه در کش و درخواست قفل می‌شود."""
from __future__ import annotations

import hashlib

PROMPT_VERSION = "1"

TEMPLATE = (
    "You score how strongly a text shows each label. Temperature 0.\n"
    "Return ONLY JSON: {{\"scores\": {{\"<label>\": <0..1>, ...}}}}\n"
    "Labels: {labels}\n\nText: {text}"
)


def render(text: str, candidates: list[str]) -> str:
    return TEMPLATE.format(labels=", ".join(candidates), text=text)


def template_hash() -> str:
    return hashlib.sha256(f"{PROMPT_VERSION}|{TEMPLATE}".encode()).hexdigest()[:12]
