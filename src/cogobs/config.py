from pathlib import Path
from typing import Any

import yaml


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(merged.get(key), dict) and isinstance(value, dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load(path: str) -> dict[str, Any]:
    p = Path(path)
    cfg = yaml.safe_load(p.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError(f"Configuration must be a mapping: {p}")
    parent = cfg.pop("extends", None)
    if parent:
        return _merge(load(str(p.parent / parent)), cfg)
    return cfg


def validate(cfg: dict[str, Any]) -> None:
    if not isinstance(cfg.get("version"), int) or cfg["version"] < 1:
        raise ValueError("config.version must be a positive integer")

    langs = cfg.get("langs")
    if (
        not isinstance(langs, list)
        or not langs
        or any(
            not isinstance(lang, str) or lang not in {"fa", "ar", "en"}
            for lang in langs
        )
        or len(langs) != len(set(langs))
    ):
        raise ValueError("config.langs must contain unique supported language codes")

    abstain = cfg.get("abstain")
    if not isinstance(abstain, dict):
        raise ValueError("config.abstain must be a mapping")
    thresholds = dict(abstain.get("triage_modes", {}))
    thresholds["default"] = abstain
    for mode, threshold in thresholds.items():
        if not isinstance(threshold, dict):
            raise ValueError(f"abstain threshold for {mode} must be a mapping")
        floor = threshold.get("floor")
        ceiling = threshold.get("ceiling")
        if (
            not isinstance(floor, (int, float))
            or not isinstance(ceiling, (int, float))
            or not 0 <= floor < ceiling <= 1
        ):
            raise ValueError(f"abstain thresholds for {mode} must satisfy 0 <= floor < ceiling <= 1")
    if abstain.get("triage_mode") not in abstain.get("triage_modes", {}):
        raise ValueError("abstain.triage_mode must name a configured triage mode")

    cost = cfg.get("cost")
    if not isinstance(cost, dict) or any(
        not isinstance(cost.get(key), (int, float)) or cost[key] < 0
        for key in ("c_fp", "c_fn", "c_queue")
    ):
        raise ValueError("config.cost must define non-negative c_fp, c_fn, and c_queue")

    gates = cfg.get("gates")
    if not isinstance(gates, dict) or any(
        not isinstance(value, (int, float)) or not 0 <= value <= 1
        for value in gates.values()
    ):
        raise ValueError("config.gates values must be numeric and between 0 and 1")

    backend = cfg.get("backend")
    if not isinstance(backend, dict):
        raise ValueError("config.backend must be a mapping")
    for key in ("embed_dim", "llm_budget"):
        value = backend.get(key)
        if not isinstance(value, int) or value < 1:
            raise ValueError(f"config.backend.{key} must be a positive integer")
