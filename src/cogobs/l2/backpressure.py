"""محدودیت هم‌زمانی و قطع‌کنندهٔ مدار برای LLM. نسخه: 1"""
from __future__ import annotations

import threading
import time
from collections import deque

FAIL_WINDOW = 20
FAIL_RATIO = 0.50
COOLDOWN_S = 60.0
MIN_SAMPLES = 5


class GuardedLLM:
    """پوشش امن دور بک‌اند. مدار باز = افت به بک‌اند پشتیبان."""

    def __init__(
        self,
        inner,
        fallback,
        max_concurrent: int = 4,
        fail_window: int = FAIL_WINDOW,
        fail_ratio: float = FAIL_RATIO,
        cooldown_s: float = COOLDOWN_S,
    ):
        self.inner, self.fallback = inner, fallback
        self.sem = threading.Semaphore(max_concurrent)
        self.fail_window, self.fail_ratio = fail_window, fail_ratio
        self.cooldown_s = cooldown_s
        self._res = deque(maxlen=fail_window)
        self._open_until = 0.0
        self._lock = threading.Lock()
        self.calls = self.failures = self.short_circuits = self.fallbacks = 0

    @property
    def model_id(self) -> str:
        return getattr(self.inner, "model_id", "guarded")

    @property
    def open(self) -> bool:
        return time.monotonic() < self._open_until

    def _record(self, ok: bool) -> None:
        with self._lock:
            self._res.append(ok)
            if len(self._res) < MIN_SAMPLES:
                return
            if self._res.count(False) / len(self._res) >= self.fail_ratio:
                self._open_until = time.monotonic() + self.cooldown_s
                self._res.clear()

    def classify(self, lang, text, candidates):
        if self.open:
            self.short_circuits += 1
            self.fallbacks += 1
            return self.fallback.classify(lang, text, candidates)
        with self.sem:
            self.calls += 1
            try:
                out = self.inner.classify(lang, text, candidates)
            except Exception:
                self.failures += 1
                self._record(False)
                self.fallbacks += 1
                return self.fallback.classify(lang, text, candidates)
        self._record(True)
        return out
