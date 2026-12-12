from collections.abc import Mapping
from math import isfinite
from pathlib import Path
from typing import Any

import yaml

FLOOR_MIN, FLOOR_MAX = 0.02, 0.90
CEIL_MIN, CEIL_MAX = 0.05, 0.98
MIN_GAP = 0.05


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(merged.get(key), dict) and isinstance(value, dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _read_mapping(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"Configuration must be a mapping: {path}")
    return value


def _load(path: Path, seen: set[Path]) -> dict[str, Any]:
    resolved = path.resolve()
    if resolved in seen:
        raise ValueError(f"Configuration inheritance cycle at {resolved}")
    seen.add(resolved)
    cfg = _read_mapping(resolved)
    parent = cfg.pop("extends", None)
    if parent is not None:
        if not isinstance(parent, str) or not parent:
            raise ValueError(f"Configuration 'extends' must be a path: {resolved}")
        cfg = _merge(_load(resolved.parent / parent, seen), cfg)
    seen.remove(resolved)

    abstain = cfg.get("abstain")
    if isinstance(abstain, dict):
        thresholds_file = abstain.pop("thresholds_file", None)
        if thresholds_file is not None:
            if not isinstance(thresholds_file, str) or not thresholds_file:
                raise ValueError("abstain.thresholds_file must be a path string")
            configured_path = Path(thresholds_file)
            candidates = [configured_path]
            if not configured_path.is_absolute():
                candidates = [
                    resolved.parent / configured_path,
                    resolved.parent.parent / configured_path,
                    configured_path,
                ]
            threshold_path = next((candidate for candidate in candidates if candidate.is_file()), None)
            if threshold_path is not None:
                external = _read_mapping(threshold_path)
                external_abstain = external.get("abstain")
                if not isinstance(external_abstain, dict):
                    raise ValueError(
                        f"Threshold file must contain an abstain mapping: {threshold_path}"
                    )
                cfg["abstain"] = _merge(abstain, external_abstain)
    return cfg


def load(path: str | Path) -> dict[str, Any]:
    return _load(Path(path), set())


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def base_thresholds(cfg: Mapping[str, Any], lang: str) -> tuple[float, float]:
    abstain = cfg["abstain"]
    per_language_values = abstain.get("per_lang", {})
    if not isinstance(per_language_values, Mapping):
        raise TypeError("abstain.per_lang must be a mapping")
    per_language = per_language_values.get(lang)
    if per_language is not None and not isinstance(per_language, Mapping):
        raise TypeError(f"Invalid abstain thresholds for language {lang}")
    thresholds = per_language or abstain
    floor, ceiling = thresholds.get("floor"), thresholds.get("ceiling")
    if (
        isinstance(floor, bool)
        or not isinstance(floor, (int, float))
        or isinstance(ceiling, bool)
        or not isinstance(ceiling, (int, float))
        or not isfinite(floor)
        or not isfinite(ceiling)
    ):
        raise ValueError(f"Invalid abstain thresholds for language {lang or 'default'}")
    return float(floor), float(ceiling)


def mode_delta(cfg: Mapping[str, Any], mode: str) -> float:
    modes = cfg["abstain"]["triage_modes"]
    settings = modes.get(mode, {})
    return float(settings.get("delta", 0.0))


def mode_sla(cfg: Mapping[str, Any], mode: str) -> float:
    return float(cfg["abstain"]["triage_modes"][mode]["sla_hours"])


def thresholds_for(
    cfg: Mapping[str, Any], lang: str, mode: str = "normal"
) -> tuple[float, float]:
    base_floor, base_ceiling = base_thresholds(cfg, lang)
    delta = mode_delta(cfg, mode)
    floor = _clamp(base_floor + delta, FLOOR_MIN, FLOOR_MAX)
    ceiling = _clamp(base_ceiling + delta, floor + MIN_GAP, CEIL_MAX)
    return round(floor, 3), round(ceiling, 3)


def validate(cfg: dict[str, Any]) -> None:
    version = cfg.get("version")
    if type(version) is not int or version < 1:
        raise ValueError("config.version must be a positive integer")

    langs = cfg.get("langs")
    supported_langs = {"fa", "ar", "en"}
    if (
        not isinstance(langs, list)
        or not langs
        or any(not isinstance(lang, str) or lang not in supported_langs for lang in langs)
        or len(langs) != len(set(langs))
    ):
        raise ValueError("config.langs must contain unique supported language codes")

    abstain = cfg.get("abstain")
    if not isinstance(abstain, dict):
        raise TypeError("config.abstain must be a mapping")
    floor, ceiling = base_thresholds(cfg, "")
    if (
        not isfinite(floor)
        or not isfinite(ceiling)
        or not 0 <= floor < ceiling <= 1
    ):
        raise ValueError("abstain base thresholds must satisfy 0 <= floor < ceiling <= 1")
    per_lang = abstain.get("per_lang", {})
    if not isinstance(per_lang, dict):
        raise TypeError("abstain.per_lang must be a mapping")
    for lang, thresholds in per_lang.items():
        if not isinstance(lang, str) or lang not in supported_langs or not isinstance(thresholds, dict):
            raise TypeError(f"Invalid per-language abstain thresholds for {lang}")
        lang_floor = thresholds.get("floor")
        lang_ceiling = thresholds.get("ceiling")
        if (
            not isinstance(lang_floor, (int, float))
            or isinstance(lang_floor, bool)
            or not isfinite(lang_floor)
            or not isinstance(lang_ceiling, (int, float))
            or isinstance(lang_ceiling, bool)
            or not isfinite(lang_ceiling)
            or not 0 <= lang_floor < lang_ceiling <= 1
        ):
            raise ValueError(f"Invalid abstain thresholds for language {lang}")

    modes = abstain.get("triage_modes")
    if not isinstance(modes, dict) or not modes:
        raise ValueError("abstain.triage_modes must be a non-empty mapping")
    for mode, settings in modes.items():
        if not isinstance(settings, dict):
            raise TypeError(f"abstain triage mode {mode} must be a mapping")
        delta = settings.get("delta")
        sla = settings.get("sla_hours")
        if (
            not isinstance(delta, (int, float))
            or isinstance(delta, bool)
            or not isfinite(delta)
        ):
            raise ValueError(f"abstain triage mode {mode} needs a finite delta")
        if (
            not isinstance(sla, (int, float))
            or isinstance(sla, bool)
            or not isfinite(sla)
            or sla <= 0
        ):
            raise ValueError(f"abstain triage mode {mode} needs positive sla_hours")

    cost = cfg.get("cost")
    if not isinstance(cost, dict) or any(
        not isinstance(cost.get(key), (int, float))
        or isinstance(cost.get(key), bool)
        or not isfinite(cost[key])
        or cost[key] < 0
        for key in ("c_fp", "c_fn", "c_queue")
    ):
        raise ValueError("config.cost must define non-negative c_fp, c_fn, and c_queue")

    gates = cfg.get("gates")
    if not isinstance(gates, dict) or not {
        "alpha_min",
        "min_support",
        "u_p_given_v_min",
    } <= gates.keys():
        raise ValueError(
            "config.gates must define alpha_min, min_support, and u_p_given_v_min"
        )
    alpha_min = gates["alpha_min"]
    if (
        not isinstance(alpha_min, (int, float))
        or isinstance(alpha_min, bool)
        or not isfinite(alpha_min)
        or not 0 <= alpha_min <= 1
    ):
        raise ValueError("config.gates.alpha_min must be finite and between 0 and 1")
    min_support = gates["min_support"]
    if type(min_support) is not int or min_support < 0:
        raise ValueError("config.gates.min_support must be a non-negative integer")
    u_min = gates["u_p_given_v_min"]
    if (
        not isinstance(u_min, (int, float))
        or isinstance(u_min, bool)
        or not isfinite(u_min)
        or not 0 <= u_min <= 1
    ):
        raise ValueError(
            "config.gates.u_p_given_v_min must be finite and between 0 and 1"
        )

    backend = cfg.get("backend")
    if not isinstance(backend, dict):
        raise TypeError("config.backend must be a mapping")
    for key in ("embed_dim", "llm_budget"):
        value = backend.get(key)
        if type(value) is not int or value < 1:
            raise ValueError(f"config.backend.{key} must be a positive integer")

    l3 = cfg.get("l3")
    if l3 is not None:
        if not isinstance(l3, dict):
            raise TypeError("config.l3 must be a mapping")
        for key in ("window_hours", "min_docs", "min_lift", "max_antag", "boot", "min_boot_valid"):
            if key not in l3:
                raise ValueError(f"config.l3.{key} is required")
        if (
            not isinstance(l3["window_hours"], (int, float))
            or isinstance(l3["window_hours"], bool)
            or not isfinite(l3["window_hours"])
            or l3["window_hours"] <= 0
        ):
            raise ValueError("config.l3.window_hours must be positive")
        if type(l3["min_docs"]) is not int or l3["min_docs"] < 1:
            raise ValueError("config.l3.min_docs must be a positive integer")
        if type(l3["boot"]) is not int or l3["boot"] < 1:
            raise ValueError("config.l3.boot must be a positive integer")
        if type(l3["min_boot_valid"]) is not int or l3["min_boot_valid"] < 1:
            raise ValueError("config.l3.min_boot_valid must be a positive integer")
        if l3["min_boot_valid"] > l3["boot"]:
            raise ValueError("config.l3.min_boot_valid cannot exceed boot")
        if (
            not isinstance(l3["min_lift"], (int, float))
            or isinstance(l3["min_lift"], bool)
            or not isfinite(l3["min_lift"])
            or l3["min_lift"] < 0
        ):
            raise ValueError("config.l3.min_lift must be non-negative")
        if (
            not isinstance(l3["max_antag"], (int, float))
            or isinstance(l3["max_antag"], bool)
            or not isfinite(l3["max_antag"])
            or not 0 <= l3["max_antag"] <= 1
        ):
            raise ValueError("config.l3.max_antag must be between 0 and 1")
