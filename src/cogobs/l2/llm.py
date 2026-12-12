from __future__ import annotations

import hashlib
import json
import urllib.request
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from .budget import TokenBudget
from .contract import validate
from .prompt import PROMPT_VERSION, template_hash


class LLMBackend(Protocol):
    def classify(self, lang: str, text: str, candidates: list[str]) -> dict[str, float]: ...


class MockLLM:
    model_id = f"mock-v1-p{PROMPT_VERSION}"

    def __init__(self, embedder=None):
        self.embedder = embedder

    def classify(self, lang: str, text: str, candidates: list[str]) -> dict[str, float]:
        if lang not in {"fa", "ar", "en"}:
            raise ValueError(f"Unsupported language: {lang}")
        from .rules import apply

        weights: dict[str, float] = {}
        for hit in apply(text):
            weights[hit.vector] = max(weights.get(hit.vector, 0.0), hit.weight)
        return {candidate: weights.get(candidate, 0.0) for candidate in candidates}


class HttpLLM:
    def __init__(
        self,
        url: str,
        budget: TokenBudget | None = None,
        *,
        timeout: float = 30.0,
        model_id: str = "",
        cache_dir: str | Path = ".cache/llm",
    ):
        self.url = url
        self.budget = budget
        self.timeout = timeout
        self.model_id = model_id or url
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key(self, lang, text, candidates):
        raw = json.dumps(
            [self.model_id, PROMPT_VERSION, lang, text, sorted(candidates)],
            ensure_ascii=False,
        ).encode()
        return hashlib.sha256(raw).hexdigest()

    def classify(self, lang: str, text: str, candidates: list[str]) -> dict[str, float]:
        cache_path = self.cache_dir / f"{self._key(lang, text, candidates)}.json"
        if cache_path.is_file():
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            scores, errors = validate(cached, candidates)
            if errors:
                raise ValueError("Invalid cached classification: " + "; ".join(errors))
            return scores

        body = json.dumps(
            {
                "lang": lang,
                "text": text,
                "enum": list(candidates),
                "prompt_version": PROMPT_VERSION,
                "template_hash": template_hash(),
            },
            ensure_ascii=False,
        ).encode()
        # A conservative whitespace token estimate prevents requests exceeding the configured cap.
        estimated_tokens = max(1, len(text.split()) + len(candidates))
        if self.budget is not None:
            self.budget.consume(estimated_tokens)
        request = urllib.request.Request(
            self.url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read())
        raw_scores = payload.get("scores") if isinstance(payload, Mapping) else None
        scores, errors = validate(raw_scores, candidates)
        if errors:
            raise ValueError("Invalid classification response: " + "; ".join(errors))
        temporary_path = cache_path.with_suffix(".tmp")
        temporary_path.write_text(
            json.dumps(scores, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary_path.replace(cache_path)
        return scores
