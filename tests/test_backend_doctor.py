import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from cogobs.l2.backends import BackendUnavailable, check
from tools.backend_doctor import _is_deterministic


class Stub(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    dim = 8

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(200, {"ok": True, "dim": self.dim})

    def log_message(self, *_):
        pass


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    thread = threading.Thread(target=httpd.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}/health"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


def cfg(url, dim=8):
    return {
        "backend": {
            "embedder": "http",
            "llm": "mock",
            "embed_dim": dim,
            "health_url": url,
            "timeout_s": 5,
        }
    }


def test_healthy_backend_check_passes(server):
    check(cfg(server))


def test_backend_check_rejects_dimension_mismatch(server):
    with pytest.raises(BackendUnavailable, match="dim"):
        check(cfg(server, dim=16))


def test_backend_check_rejects_unreachable_service():
    with pytest.raises(BackendUnavailable):
        check(cfg("http://127.0.0.1:9/health"))


def test_identical_zero_vectors_are_deterministic():
    assert _is_deterministic([0.0, 0.0], [0.0, 0.0])


def test_different_vectors_fail_determinism_threshold():
    assert not _is_deterministic([1.0, 0.0], [0.0, 1.0])
