from __future__ import annotations

import json
import urllib.request
from collections.abc import Mapping
from typing import Protocol

from .budget import TokenBudget
from .contract import validate


class LLMBackend(Protocol):
    def classify(self, lang: str, text: str, candidates: list[str]) -> dict[str, float]: ...


class MockLLM:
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
        budget: TokenBudget,
        *,
        timeout: float = 30.0,
    ):
        self.url = url
        self.budget = budget
        self.timeout = timeout

    def classify(self, lang: str, text: str, candidates: list[str]) -> dict[str, float]:
        request_payload = {
            "lang": lang,
            "text": text,
            "candidates": candidates,
        }
        body = json.dumps(request_payload, ensure_ascii=False).encode("utf-8")
        # A conservative whitespace token estimate prevents requests exceeding the configured cap.
        estimated_tokens = max(1, len(text.split()) + len(candidates))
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
        return scores
