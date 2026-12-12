import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from cogobs.config import load as load_config
from cogobs.config import thresholds_for
from cogobs.config import validate as validate_config
from cogobs.l2.backends import (
    BackendUnavailable,
    build_embedder,
    build_gates,
    build_index,
    build_llm,
)
from cogobs.l2.backends import check as check_backend
from cogobs.l2.calibrate import CalibratorRegistry
from cogobs.l2.cascade import Cascade
from cogobs.l2.fingerprint import mismatch
from cogobs.l2.knn import KNN
from cogobs.l2.prompt import PROMPT_VERSION
from cogobs.taxonomy.loader import load as load_taxonomy


def describe(config: dict) -> dict[str, str]:
    backend = config["backend"]
    return {
        "embedder": backend["embedder"],
        "index": backend.get("index", "linear"),
        "llm": backend["llm"],
    }


def is_real(config: dict) -> bool:
    backend = config["backend"]
    return (
        not config.get("synthetic_only", False)
        and backend["embedder"] == "http"
        and backend["llm"] == "http"
    )


def _read_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError(f"{path}:{line_number} must be a JSON object")
                records.append(value)
    return records


def _seeds(path: Path) -> list[tuple[str, str, str]]:
    result = []
    for line_number, row in enumerate(_read_jsonl(path), start=1):
        lang, text = row.get("lang"), row.get("text")
        vector = row.get("vector_id", row.get("vector"))
        if (
            lang not in {"fa", "ar", "en"}
            or not isinstance(text, str)
            or not isinstance(vector, str)
        ):
            raise ValueError(f"{path}:{line_number} needs lang, text, and vector_id")
        result.append((lang, text, vector))
    if not result:
        raise ValueError(f"Seed file contains no usable examples: {path}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the calibration-first L2 cascade")
    parser.add_argument(
        "document_paths",
        nargs="*",
        type=Path,
        help="Document JSONL paths (alternative to --documents)",
    )
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--documents", type=Path, nargs="+", default=None)
    parser.add_argument("--seeds", type=Path, default=Path("data/seed_corpus.jsonl"))
    parser.add_argument("--gates", type=Path, default=Path("data/gates.json"))
    parser.add_argument(
        "--calibration", type=Path, default=Path("data/calibration.json")
    )
    parser.add_argument("--output", type=Path, default=Path("reports/cascade.jsonl"))
    parser.add_argument(
        "--summary", type=Path, default=Path("reports/cascade_summary.json")
    )
    parser.add_argument("--mode", choices=("calm", "normal", "surge"), default="normal")
    parser.add_argument("--allow-model-change", action="store_true")
    args = parser.parse_args()
    documents = args.documents if args.documents is not None else args.document_paths
    if not documents:
        parser.error("at least one document JSONL path is required")
    args.documents = documents

    config = load_config(args.config)
    validate_config(config)
    backend = config["backend"]
    embed_model = backend.get("embed_model_id") or backend["embed_url"]
    llm_model = backend.get("llm_model_id") or backend["llm_url"]
    fingerprint_mismatch = mismatch(config, embed_model, llm_model)
    if fingerprint_mismatch and not args.allow_model_change:
        sys.exit(
            f"{fingerprint_mismatch} — پیکرهٔ بذر کهنه است. "
            "`make frames && make fit_calibration` یا --allow-model-change"
        )
    try:
        check_backend(config)
    except BackendUnavailable as error:
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
        sys.exit(f"بک‌اند آماده نیست: {error}")
    taxonomy = load_taxonomy()
    embedder = build_embedder(config, taxonomy)
    index = build_index(config, embedder)
    knn = KNN.from_seeds(embedder, _seeds(args.seeds), index=index)
    gates = build_gates(config, str(args.gates))
    calibrator = CalibratorRegistry.load(args.calibration)
    llm = build_llm(config, embedder)
    initial_floor, initial_ceiling = thresholds_for(
        config, config["langs"][0], args.mode
    )
    cascade = Cascade(
        knn, llm, calibrator, gates, initial_floor, initial_ceiling
    )
    rows: list[dict] = []
    for path in args.documents:
        rows.extend(_read_jsonl(path))

    document_paths = {path.resolve() for path in args.documents}
    if args.output.resolve() in document_paths:
        raise ValueError("Cascade output must not overwrite the document input")
    if args.summary.resolve() in document_paths | {args.output.resolve()}:
        raise ValueError("Cascade summary must not overwrite an input or prediction file")

    n_abst = n_strong = n_ready = 0
    gated: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    effective_thresholds: dict[str, dict[str, float]] = {}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as output:
        for row in rows:
            document_id = row.get("id")
            lang = row.get("lang")
            text = row.get("body", row.get("text"))
            if (
                not isinstance(document_id, str)
                or lang not in {"fa", "ar", "en"}
                or not isinstance(text, str)
            ):
                raise ValueError(
                    "Each document needs a string id, supported lang, and body or text"
                )
            floor, ceiling = thresholds_for(config, lang, args.mode)
            effective_thresholds[lang] = {"floor": floor, "ceiling": ceiling}
            cascade.floor, cascade.ceiling = floor, ceiling
            result = cascade.as_record(document_id, lang, text)
            n_abst += result["abstained"]
            n_strong += bool(result["strong"])
            n_ready += bool(result["product_ready"])
            for coding in result["codings"]:
                sources[coding["gate_source"]] += 1
            for family in result["gated_out"]:
                gated[f"{family}|{lang}"] += 1
            result["id"] = document_id
            result["doc_id"] = row.get("doc_id", document_id)
            result["timestamp"] = row.get("timestamp")
            result["vectors"] = result["product_ready"]
            output.write(json.dumps(result, ensure_ascii=False) + "\n")
    if hasattr(index, "close"):
        index.close()
    summary = {
        "mode": args.mode,
        "backend": describe(config),
        "backend_real": is_real(config),
        "n_docs": len(rows),
        "abstained": n_abst,
        "strong": n_strong,
        "product_ready": n_ready,
        "abstention_rate": round(n_abst / len(rows), 3) if rows else 0.0,
        "strong_rate": round(n_strong / len(rows), 3) if rows else 0.0,
        "product_ready_rate": round(n_ready / len(rows), 3) if rows else 0.0,
        "gate_source_counts": dict(sources),
        "effective_thresholds": effective_thresholds,
        "gate_board": gates.as_report(),
        "gated_out": dict(gated),
        "calibrated_cells": len(calibrator.fitted()),
        "embed_cache_hit_rate": getattr(embedder, "hit_rate", None),
        "llm_calls": getattr(llm, "calls", None),
        "llm_failures": getattr(llm, "failures", None),
        "llm_short_circuits": getattr(llm, "short_circuits", None),
        "llm_fallbacks": getattr(llm, "fallbacks", None),
        "prompt_version": PROMPT_VERSION,
    }
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote cascade predictions to {args.output}")
    print(f"Wrote cascade summary to {args.summary}")


if __name__ == "__main__":
    main()
