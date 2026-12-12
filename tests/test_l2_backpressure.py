from cogobs.l2.backpressure import GuardedLLM


class _Ok:
    model_id = "inner"

    def classify(self, lang, text, candidates):
        return {c: 0.1 for c in candidates}


class _Boom:
    model_id = "boom"

    def classify(self, lang, text, candidates):
        raise RuntimeError("down")


class _Fallback:
    model_id = "fallback"

    def classify(self, lang, text, candidates):
        return {c: 0.0 for c in candidates}


def test_success_uses_inner():
    guard = GuardedLLM(_Ok(), _Fallback(), cooldown_s=0.01)
    assert guard.classify("en", "x", ["V1.1"]) == {"V1.1": 0.1}
    assert guard.calls == 1
    assert guard.fallbacks == 0


def test_failure_falls_back_and_opens_circuit():
    guard = GuardedLLM(
        _Boom(),
        _Fallback(),
        fail_window=5,
        fail_ratio=0.5,
        cooldown_s=60.0,
    )
    for _ in range(5):
        assert guard.classify("en", "x", ["V1.1"]) == {"V1.1": 0.0}
    assert guard.failures == 5
    assert guard.open is True
    before = guard.calls
    guard.classify("en", "x", ["V1.1"])
    assert guard.calls == before
    assert guard.short_circuits == 1
