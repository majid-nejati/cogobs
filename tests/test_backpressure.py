from cogobs.l2.backpressure import GuardedLLM


class Boom:
    model_id = "boom"

    def classify(self, l, t, c):
        raise RuntimeError("x")


class Ok:
    model_id = "ok"

    def classify(self, l, t, c):
        return {"V5.1": 0.9}


class FB:
    model_id = "fb"

    def classify(self, l, t, c):
        return {"V5.1": 0.1}


def test_failure_falls_back():
    g = GuardedLLM(Boom(), FB())
    assert g.classify("fa", "x", ["V5.1"]) == {"V5.1": 0.1}
    assert g.fallbacks == 1


def test_breaker_opens_after_window():
    g = GuardedLLM(Boom(), FB(), fail_ratio=0.5)
    for _ in range(5):
        g.classify("fa", "x", ["V5.1"])
    assert g.open is True


def test_open_short_circuits_without_call():
    g = GuardedLLM(Boom(), FB())
    for _ in range(5):
        g.classify("fa", "x", ["V5.1"])
    before = g.calls
    g.classify("fa", "x", ["V5.1"])
    assert g.calls == before and g.short_circuits == 1


def test_success_keeps_closed():
    g = GuardedLLM(Ok(), FB())
    for _ in range(10):
        g.classify("fa", "x", ["V5.1"])
    assert g.open is False and g.failures == 0


def test_cooldown_expires(monkeypatch):
    g = GuardedLLM(Boom(), FB(), cooldown_s=0.01)
    for _ in range(5):
        g.classify("fa", "x", ["V5.1"])
    import time

    time.sleep(0.02)
    assert g.open is False
