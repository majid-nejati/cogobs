import argparse
import json
from pathlib import Path

from cogobs.config import load as load_config
from cogobs.l3 import cooccurrence_edges, group_windows


def main() -> None:
    parser = argparse.ArgumentParser(description="Build temporal L3 co-occurrence edges")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    documents = []
    with args.input.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if line.strip():
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError(f"{args.input}:{line_number} must be a JSON object")
                documents.append(row)
    documents_by_id = {}
    for row in documents:
        document_id = row.get("doc_id", row.get("id"))
        if not isinstance(document_id, str) or not document_id:
            raise ValueError("L3 documents need a non-empty id or doc_id")
        vectors = row.get("vectors", [])
        if not isinstance(vectors, (list, tuple, set)) or any(
            not isinstance(vector, str) or not vector for vector in vectors
        ):
            raise ValueError(f"L3 document {document_id} vectors must be string IDs")
        previous = documents_by_id.get(document_id)
        if previous is None:
            documents_by_id[document_id] = {
                "id": document_id,
                "timestamp": row.get("timestamp"),
                "vectors": set(vectors),
            }
        else:
            if previous["timestamp"] != row.get("timestamp"):
                raise ValueError(f"Conflicting timestamps for L3 document {document_id}")
            previous["vectors"].update(vectors)
    config = load_config(args.config)
    settings = config["l3"]
    edges = []
    for index, window in enumerate(
        group_windows(list(documents_by_id.values()), settings["window_hours"])
    ):
        for edge in cooccurrence_edges(
            window,
            min_docs=settings["min_docs"],
            min_lift=settings["min_lift"],
            max_antag=settings["max_antag"],
            boot=settings["boot"],
            min_boot_valid=settings["min_boot_valid"],
        ):
            edges.append({"window": index, **edge})

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(edges, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(edges)} L3 edges to {args.output}")


if __name__ == "__main__":
    main()
