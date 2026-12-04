import argparse
import json
from dataclasses import asdict
from pathlib import Path

from cogobs.config import load as load_config
from cogobs.config import validate as validate_config
from cogobs.l2.backends import build_embedder, build_gates, build_index, build_llm
from cogobs.l2.cascade import Cascade
from cogobs.l2.knn import KNN
from cogobs.taxonomy.loader import load as load_taxonomy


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
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--documents", type=Path, required=True)
    parser.add_argument("--seeds", type=Path, required=True)
    parser.add_argument("--gates", type=Path, default=Path("data/gates.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("calm", "normal", "surge"), default="normal")
    args = parser.parse_args()

    config = load_config(args.config)
    validate_config(config)
    taxonomy = load_taxonomy()
    embedder = build_embedder(config, taxonomy)
    index = build_index(config, embedder)
    knn = KNN.from_seeds(embedder, _seeds(args.seeds), index=index)
    gates = build_gates(config, str(args.gates))
    cascade = Cascade(knn, build_llm(config), gates, config)

    if args.output.resolve() == args.documents.resolve():
        raise ValueError("Cascade output must not overwrite the document input")
    documents = _read_jsonl(args.documents)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as output:
        for row in documents:
            document_id, lang, text = row.get("id"), row.get("lang"), row.get("text")
            if (
                not isinstance(document_id, str)
                or lang not in {"fa", "ar", "en"}
                or not isinstance(text, str)
            ):
                raise ValueError("Each document needs a string id, supported lang, and text")
            codings = cascade.classify(lang, text, mode=args.mode)
            result = {
                "id": document_id,
                "doc_id": row.get("doc_id", document_id),
                "lang": lang,
                "timestamp": row.get("timestamp"),
                "codings": [asdict(coding) for coding in codings],
                "accepted": [
                    coding.vector
                    for coding in codings
                    if coding.decision == "positive" and coding.gate_state == "open"
                ],
            }
            result["vectors"] = result["accepted"]
            output.write(json.dumps(result, ensure_ascii=False) + "\n")
    if hasattr(index, "close"):
        index.close()
    print(f"Wrote cascade predictions to {args.output}")


if __name__ == "__main__":
    main()
