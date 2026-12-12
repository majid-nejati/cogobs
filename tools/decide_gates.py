"""Combine family agreement and evaluation evidence into fail-closed gates."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from cogobs.config import load as load_config
from cogobs.config import validate as validate_config
from cogobs.taxonomy.loader import LANGUAGES, Taxonomy
from cogobs.taxonomy.loader import load as load_taxonomy

RANK = {"unverified": 0, "closed": 1, "edge": 2, "open": 3}


def build_unverified_gates(
    taxonomy: Taxonomy, langs: list[str]
) -> list[dict[str, Any]]:
    if not langs or any(lang not in LANGUAGES for lang in langs):
        raise ValueError("langs must contain supported language codes")
    if len(set(langs)) != len(langs):
        raise ValueError("langs must not contain duplicates")
    return [
        {
            "family": family,
            "vector": vector.id,
            "scope": "vector",
            "lang": lang,
            "alpha": None,
            "support": 0,
            "ci": [None, None],
            "verified": False,
            "state": "unverified",
        }
        for family in taxonomy.families()
        for vector in sorted(taxonomy.in_family(family), key=lambda item: item.id)
        for lang in langs
    ]


def write_gates(
    taxonomy: Taxonomy, langs: list[str], output_path: Path
) -> list[dict[str, Any]]:
    gates = build_unverified_gates(taxonomy, langs)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps({"gates": gates}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return gates


def build_decisions(
    alpha_report: dict[str, Any],
    family_eval: dict[str, Any],
    min_support: int,
    taxonomy: Taxonomy,
) -> dict[str, dict[str, Any]]:
    if type(min_support) is not int or min_support < 0:
        raise ValueError("min_support must be a non-negative integer")
    gates: dict[str, dict[str, Any]] = {}
    for cell, evidence in sorted(alpha_report.items()):
        if not isinstance(evidence, dict):
            raise TypeError(f"Alpha evidence for {cell} must be an object")
        family = evidence.get("family")
        lang = evidence.get("lang")
        vector = evidence.get("vector")
        scope = evidence.get("scope", "vector" if vector else "family")
        if not isinstance(family, str) or not family:
            raise ValueError(f"Alpha evidence for {cell} is missing family")
        if not isinstance(lang, str) or not lang:
            raise ValueError(f"Alpha evidence for {cell} is missing lang")
        if scope not in ("family", "vector"):
            raise ValueError(f"Alpha evidence for {cell} has invalid scope")
        if scope == "vector" and (not isinstance(vector, str) or not vector):
            raise ValueError(f"Alpha evidence for {cell} is missing vector")

        alpha_state = evidence.get("state")
        if alpha_state not in RANK:
            alpha_state = "unverified"
        evaluation = family_eval.get(cell, {})
        if not isinstance(evaluation, dict):
            raise TypeError(f"Evaluation evidence for {cell} must be an object")
        support = evaluation.get("support", 0)
        if isinstance(support, bool) or not isinstance(support, int) or support < 0:
            raise ValueError(f"Evaluation support for {cell} must be a non-negative integer")

        candidate = alpha_state
        if evaluation.get("usable") is not True or support < min_support:
            candidate = "unverified"
        state = min((candidate, alpha_state), key=RANK.__getitem__)

        ci = evidence.get("ci")
        if isinstance(ci, list) and len(ci) == 2:
            ci_low, ci_high = ci
        else:
            ci_low = evidence.get("ci_low")
            ci_high = evidence.get("ci_high")

        key = f"{vector}|{lang}" if scope == "vector" else f"{family}|{lang}"
        gates[key] = {
            "family": family,
            "lang": lang,
            "alpha": evidence.get("alpha"),
            "ci": [ci_low, ci_high],
            "support": support,
            "alpha_support": evidence.get("n_units", evidence.get("support", 0)),
            "f1": evaluation.get("f1"),
            "scope": scope,
            "vector": vector if scope == "vector" else None,
            "state": state,
        }

    # شاهد خانواده به بردارهایش پخش می‌شود، با علامت قرضی.
    # مدخل دقیق موجود، پخش را شکست می‌دهد.
    for key, gate in list(gates.items()):
        if gate["scope"] != "family":
            continue
        for vector in taxonomy.in_family(gate["family"]):
            vector_key = f"{vector.id}|{gate['lang']}"
            gates.setdefault(
                vector_key,
                {
                    **gate,
                    "vector": vector.id,
                    "scope": "vector",
                    "derived": "family",
                },
            )
    return gates


def write_decisions(
    alpha_path: Path,
    evaluation_path: Path,
    output_path: Path,
    min_support: int,
    taxonomy: Taxonomy | None = None,
) -> dict[str, dict[str, Any]]:
    alpha_report = json.loads(alpha_path.read_text(encoding="utf-8"))
    if not isinstance(alpha_report, dict):
        raise TypeError("Alpha report must contain an object")
    if evaluation_path.exists():
        family_eval = json.loads(evaluation_path.read_text(encoding="utf-8"))
        if not isinstance(family_eval, dict):
            raise TypeError("Family evaluation report must contain an object")
    else:
        family_eval = {}
    gates = build_decisions(
        alpha_report,
        family_eval,
        min_support,
        taxonomy if taxonomy is not None else load_taxonomy(),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(gates, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return gates


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Combine family agreement and evaluation evidence into gates"
    )
    parser.add_argument("--alpha", type=Path, default=Path("reports/alpha.json"))
    parser.add_argument(
        "--family-eval", type=Path, default=Path("reports/family_eval.json")
    )
    parser.add_argument("--output", type=Path, default=Path("data/gates.json"))
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    validate_config(config)
    gates = write_decisions(
        args.alpha,
        args.family_eval,
        args.output,
        config["gates"]["min_support"],
        load_taxonomy(),
    )
    for key, gate in sorted(gates.items()):
        print(
            f"{key:8s} α={gate['alpha']} F1={gate['f1']} "
            f"n={gate['support']} → {gate['state']}"
        )


if __name__ == "__main__":
    main()
