from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from cogobs.l2.budget import TokenBudget
from cogobs.l2.llm import HttpLLM, MockLLM
from services import llm_server


class _Generator:
    def __init__(self, generated_text):
        self.generated_text = generated_text
        self.calls = 0

    def __call__(self, prompt, **kwargs):
        self.calls += 1
        assert "Allowed labels: " in prompt
        assert kwargs["do_sample"] is False
        assert kwargs["temperature"] == 0.0
        return [{"generated_text": self.generated_text}]


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(
        llm_server,
        "_pipe",
        _Generator('{"scores": {"V5.1": 0.81, "V5.2": 0.2, "UNKNOWN": 0.9}}'),
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), llm_server.H)
    thread = threading.Thread(target=httpd.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


def test_health_and_http_llm_use_enum_contract(server, tmp_path):
    with urllib.request.urlopen(f"{server}/health") as response:
        health = json.loads(response.read())
    assert health == {
        "ok": True,
        "model": llm_server.MODEL,
        "dim": 0,
        "version": "1",
    }

    client = HttpLLM(
        f"{server}/classify",
        TokenBudget(limit=100),
        cache_dir=tmp_path,
    )
    assert client.classify("fa", "متن نمونه", ["V5.1", "V5.2"]) == {
        "V5.1": 0.81,
        "V5.2": 0.2,
    }


def test_llm_model_id_scopes_cache_key():
    first = HttpLLM(
        "http://llm/classify",
        TokenBudget(limit=100),
        model_id="classifier-v1",
    )
    second = HttpLLM(
        "http://llm/classify",
        TokenBudget(limit=100),
        model_id="classifier-v2",
    )

    assert first._key("fa", "sample", ["V5.2", "V5.1"]) == first._key(
        "fa", "sample", ["V5.1", "V5.2"]
    )
    assert first._key("fa", "sample", ["V5.1"]) != second._key(
        "fa", "sample", ["V5.1"]
    )
    assert MockLLM.model_id == "mock-v1-p1"


def test_http_llm_caches_by_model_id_and_does_not_spend_budget_on_hit(
    server, tmp_path
):
    url = f"{server}/classify"
    first_budget = TokenBudget(limit=100)
    first = HttpLLM(
        url,
        first_budget,
        model_id="classifier-v1",
        cache_dir=tmp_path,
    )
    expected = {"V5.1": 0.81, "V5.2": 0.2}

    assert first.classify("fa", "متن نمونه", ["V5.1", "V5.2"]) == expected
    spent_after_miss = first_budget.spent

    second_budget = TokenBudget(limit=100)
    second = HttpLLM(
        url,
        second_budget,
        model_id="classifier-v1",
        cache_dir=tmp_path,
    )
    assert second.classify("fa", "متن نمونه", ["V5.2", "V5.1"]) == expected

    assert llm_server._pipe.calls == 1
    assert first_budget.spent == spent_after_miss
    assert second_budget.spent == 0

    other_model = HttpLLM(
        url,
        TokenBudget(limit=100),
        model_id="classifier-v2",
        cache_dir=tmp_path,
    )
    other_model.classify("fa", "متن نمونه", ["V5.1", "V5.2"])
    assert llm_server._pipe.calls == 2


def test_parse_filters_labels_and_enforces_coverage():
    assert llm_server.parse(
        '{"scores":{"V5.1":1.2,"V5.2":0.2,"UNKNOWN":0.8}}',
        {"V5.1", "V5.2"},
    ) == {"V5.1": 1.0, "V5.2": 0.2}
    assert (
        llm_server.parse('{"scores":{"V5.1":0.8}}', {"V5.1", "V5.2", "V5.3"})
        == {}
    )


def test_invalid_classification_request_returns_422(server):
    request = urllib.request.Request(
        f"{server}/classify",
        data=json.dumps(
            {"lang": "fa", "text": "text", "enum": ["V5.1", "V5.1"]}
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request)

    assert error.value.code == 422


def test_incomplete_model_scores_return_502(server, monkeypatch):
    monkeypatch.setattr(
        llm_server,
        "_pipe",
        _Generator('{"scores": {"V5.1": 0.8}}'),
    )
    request = urllib.request.Request(
        f"{server}/classify",
        data=json.dumps(
            {"lang": "fa", "text": "text", "enum": ["V5.1", "V5.2", "V5.3"]}
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request)

    assert error.value.code == 502
