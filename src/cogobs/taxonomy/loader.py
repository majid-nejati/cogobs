import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TAXONOMY_PATH = Path(__file__).parents[3] / "data" / "vector_taxonomy.json"
LANGUAGES = ("fa", "ar", "en")


@dataclass(frozen=True)
class Vector:
    id: str
    family: str
    definition: str
    exemplars: dict[str, list[str]]
    dims: dict[str, Any]


class Taxonomy:
    def __init__(self, raw: Mapping[str, Any]):
        if not isinstance(raw, Mapping):
            raise ValueError("Taxonomy root must be a mapping")
        self._v: dict[str, Vector] = {}
        for fam, node in raw.items():
            if not isinstance(fam, str) or not fam:
                raise ValueError("Taxonomy family ids must be non-empty strings")
            if not isinstance(node, Mapping):
                raise ValueError(f"Taxonomy family {fam} must be a mapping")
            subs = node.get("sub")
            dims = node.get("dims")
            if not isinstance(subs, Mapping) or not subs:
                raise ValueError(f"Taxonomy family {fam} must define a non-empty sub mapping")
            if not isinstance(dims, Mapping):
                raise ValueError(f"Taxonomy family {fam} must define dims as a mapping")
            for vid, sub in subs.items():
                if not isinstance(vid, str) or not vid.startswith(fam + ".") or len(vid) <= len(fam) + 1:
                    raise ValueError(f"شناسهٔ ناسازگار: {vid} زیر {fam}")
                if vid in self._v:
                    raise ValueError(f"Duplicate taxonomy vector id: {vid}")
                if not isinstance(sub, Mapping):
                    raise ValueError(f"Taxonomy vector {vid} must be a mapping")
                definition = sub.get("def")
                if not isinstance(definition, str) or not definition.strip():
                    raise ValueError(f"Taxonomy vector {vid} must define a non-empty def")
                exemplars: dict[str, list[str]] = {}
                for lang in LANGUAGES:
                    examples = sub.get(lang)
                    if isinstance(examples, str):
                        examples = [examples]
                    if (
                        not isinstance(examples, list)
                        or not examples
                        or any(not isinstance(text, str) or not text.strip() for text in examples)
                    ):
                        raise ValueError(
                            f"Taxonomy vector {vid} must define non-empty {lang} exemplars"
                        )
                    exemplars[lang] = examples
                self._v[vid] = Vector(
                    vid,
                    fam,
                    definition,
                    exemplars,
                    dict(dims),
                )

    def __len__(self):
        return len(self._v)

    def get(self, vid: str) -> Vector:
        return self._v[vid]

    def families(self):
        return sorted({v.family for v in self._v.values()})

    def in_family(self, fam: str):
        return [v for v in self._v.values() if v.family == fam]


def load(path: Path = TAXONOMY_PATH) -> Taxonomy:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid taxonomy JSON in {path}: {error.msg}") from error
    return Taxonomy(raw)
