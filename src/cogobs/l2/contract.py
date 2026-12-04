from __future__ import annotations

from collections.abc import Mapping, Sequence

CONTRACT_VERSION = "1"
MIN_COVERAGE = 0.50


def validate(raw: object, candidates: Sequence[str]) -> tuple[dict[str, float], list[str]]:
    errors: list[str] = []
    allowed = set(candidates)
    if not isinstance(raw, Mapping):
        return {}, ["Classification response must be a mapping"]
    clean: dict[str, float] = {}
    for key, value in raw.items():
        if key not in allowed:
            errors.append(f"Unknown vector ID: {key}")
            continue
        if isinstance(value, bool):
            errors.append(f"Non-numeric value for {key}")
            continue
        try:
            score = float(value)
        except (TypeError, ValueError):
            errors.append(f"Non-numeric value for {key}")
            continue
        if not 0.0 <= score <= 1.0:
            errors.append(f"Out-of-range value: {key}={score}")
            continue
        clean[key] = round(score, 3)
    if not clean:
        errors.append("No valid vector IDs returned")
    elif len(clean) < len(allowed) * MIN_COVERAGE:
        errors.append(f"Low coverage: {len(clean)}/{len(allowed)}")
    return clean, errors
