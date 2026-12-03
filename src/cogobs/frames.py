import json
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from cogobs.normalize import NORMALIZER_VERSION
from cogobs.taxonomy.loader import Taxonomy

FRAME_FIELDS = ("frame_id", "vector_id", "family", "lang", "text", "normalizer_version")
SUPPORTED_LANGUAGES = {"fa", "ar", "en"}


def iter_frames(taxonomy: Taxonomy) -> Iterator[dict[str, Any]]:
    for family in taxonomy.families():
        for vector in taxonomy.in_family(family):
            for lang, exemplars in vector.exemplars.items():
                for index, text in enumerate(exemplars):
                    yield {
                        "frame_id": f"{vector.id}:{lang}:{index}",
                        "vector_id": vector.id,
                        "family": vector.family,
                        "lang": lang,
                        "text": text,
                        "normalizer_version": NORMALIZER_VERSION,
                    }


def validate_frame(frame: Mapping[str, Any]) -> None:
    missing = [field for field in FRAME_FIELDS if field not in frame]
    if missing:
        raise ValueError(f"Frame missing required fields: {', '.join(missing)}")
    for field in ("frame_id", "vector_id", "family", "text", "normalizer_version"):
        value = frame[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Frame field {field} must be a non-empty string")
    if not isinstance(frame["lang"], str) or frame["lang"] not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported frame language: {frame['lang']}")


def write_frames(path: Path, taxonomy: Taxonomy) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="\n") as output:
        for frame in iter_frames(taxonomy):
            validate_frame(frame)
            output.write(json.dumps(frame, ensure_ascii=False) + "\n")
            count += 1
    return count


def read_frames(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                frame = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSON at {path}:{line_number}: {error.msg}") from error
            if not isinstance(frame, dict):
                raise ValueError(f"Frame at {path}:{line_number} must be a JSON object")
            try:
                validate_frame(frame)
            except ValueError as error:
                raise ValueError(f"Invalid frame at {path}:{line_number}: {error}") from error
            yield frame
