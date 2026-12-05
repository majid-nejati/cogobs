from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from cogobs.l2.embed import HttpEmbedder
from services import embed_server


class _Batch(list):
    def tolist(self):
        return list(self)


class _Model:
    def __init__(self):
        self.batches = []

    def get_sentence_embedding_dimension(self):
        return 2

    def encode(self, texts, normalize_embeddings):
        assert normalize_embeddings is True
        self.batches.append(list(texts))
        return _Batch([[1.0, 0.0] for _ in texts])


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(embed_server, "_model", _Model())
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), embed_server.H)
    thread = threading.Thread(target=httpd.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


def _post(url, payload):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request) as response:
        return response.status, json.loads(response.read())


def test_health_and_single_and_batch_embedding(server):
    with urllib.request.urlopen(f"{server}/health") as response:
        health = json.loads(response.read())
    assert health["ok"] is True
    assert health["dim"] == 2
    assert health["version"] == "1"

    status, single = _post(f"{server}/embed", {"lang": "fa", "text": "سلام"})
    assert status == 200
    assert single == {"vectors": [[1.0, 0.0]]}

    status, batch = _post(
        f"{server}/embed", {"lang": "fa", "texts": ["سلام", "درود"]}
    )
    assert status == 200
    assert batch == {"vectors": [[1.0, 0.0], [1.0, 0.0]]}


def test_http_embedder_accepts_backend_vector_response(server):
    embedder = HttpEmbedder(f"{server}/embed", dim=2)

    assert embedder.embed("fa", "سلام") == [1.0, 0.0]


def test_http_embedder_model_id_defaults_to_url_or_can_be_set():
    url = "http://127.0.0.1:8100/embed"

    assert HttpEmbedder(url).model_id == url
    assert HttpEmbedder(url, model_id="bge-m3-v1").model_id == "bge-m3-v1"


def test_http_embedder_sends_configured_batch_sizes(server):
    embedder = HttpEmbedder(f"{server}/embed", dim=2, batch=2)

    vectors = embedder.embed_many("fa", ["a", "b", "c", "d", "e"])

    assert vectors == [[1.0, 0.0]] * 5
    assert embed_server._model.batches == [["a", "b"], ["c", "d"], ["e"]]


def test_http_embedder_rejects_non_positive_batch_size():
    with pytest.raises(ValueError, match="batch size"):
        HttpEmbedder("http://127.0.0.1/embed", batch=0)


def test_invalid_embedding_request_returns_422(server):
    request = urllib.request.Request(
        f"{server}/embed",
        data=json.dumps({"lang": "xx", "text": "text"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request)

    assert error.value.code == 422
