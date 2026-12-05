"""Multilingual reference embedding server. stdlib + sentence-transformers."""
from __future__ import annotations

import json
import math
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-m3")
PORT = int(os.environ.get("EMBED_PORT", "8100"))
MAX_REQUEST_BYTES = 1_048_576
SUPPORTED_LANGUAGES = {"fa", "ar", "en"}
_model: Any = None
_model_lock = threading.Lock()


def model():
    global _model
    with _model_lock:
        if _model is None:
            os.environ["HF_HUB_OFFLINE"] = "1"
            os.environ["TRANSFORMERS_OFFLINE"] = "1"
            from sentence_transformers import SentenceTransformer

            _model = SentenceTransformer(MODEL)
    return _model


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _get_model(self):
        try:
            return model()
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            print(f"embedding model unavailable: {error}", file=sys.stderr)
            self._send(503, {"error": "embedding model unavailable"})
            return None

    def _read_json(self) -> dict[str, Any] | None:
        content_type = self.headers.get("Content-Type", "")
        if content_type.split(";", 1)[0].strip().lower() != "application/json":
            self.close_connection = True
            self._send(415, {"error": "content type must be application/json"})
            return None

        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            self.close_connection = True
            self._send(411, {"error": "content length is required"})
            return None
        try:
            length = int(raw_length)
        except ValueError:
            self.close_connection = True
            self._send(400, {"error": "invalid content length"})
            return None
        if length < 0:
            self.close_connection = True
            self._send(400, {"error": "invalid content length"})
            return None
        if length > MAX_REQUEST_BYTES:
            self.close_connection = True
            self._send(413, {"error": "request body is too large"})
            return None

        body = self.rfile.read(length)
        if len(body) != length:
            self.close_connection = True
            self._send(400, {"error": "incomplete request body"})
            return None
        try:
            payload = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send(400, {"error": "bad json"})
            return None
        if not isinstance(payload, dict):
            self._send(422, {"error": "request must be a JSON object"})
            return None
        return payload

    def do_GET(self) -> None:
        if self.path != "/health":
            self._send(404, {"error": "not found"})
            return
        embedder = self._get_model()
        if embedder is None:
            return
        try:
            dimension = embedder.get_sentence_embedding_dimension()
        except (AttributeError, RuntimeError, ValueError) as error:
            print(f"embedding model dimension unavailable: {error}", file=sys.stderr)
            self._send(503, {"error": "embedding model dimension unavailable"})
            return
        if type(dimension) is not int or dimension < 1:
            self._send(503, {"error": "embedding model returned an invalid dimension"})
            return
        self._send(
            200,
            {"ok": True, "model": MODEL, "dim": dimension, "version": "1"},
        )

    def do_POST(self) -> None:
        if self.path != "/embed":
            self.close_connection = True
            self._send(404, {"error": "not found"})
            return
        payload = self._read_json()
        if payload is None:
            return

        lang = payload.get("lang")
        if not isinstance(lang, str) or lang not in SUPPORTED_LANGUAGES:
            self._send(422, {"error": "unsupported or missing language"})
            return
        has_text = "text" in payload
        has_texts = "texts" in payload
        if has_text == has_texts:
            self._send(422, {"error": "provide either text or texts"})
            return

        if has_text:
            text = payload["text"]
            if not isinstance(text, str) or not text.strip():
                self._send(422, {"error": "text must be a non-empty string"})
            else:
                self._embed(lang, [text])
            return

        texts = payload["texts"]
        if (
            not isinstance(texts, list)
            or not texts
            or any(not isinstance(text, str) or not text.strip() for text in texts)
        ):
            self._send(422, {"error": "texts must be a non-empty list of strings"})
            return
        self._embed(lang, texts)

    def _embed(self, lang: str, texts: list[str]) -> None:
        embedder = self._get_model()
        if embedder is None:
            return
        try:
            dimension = embedder.get_sentence_embedding_dimension()
            vectors = embedder.encode(texts, normalize_embeddings=True).tolist()
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            print(f"embedding request failed for {lang}: {error}", file=sys.stderr)
            self._send(500, {"error": "embedding request failed"})
            return
        if type(dimension) is not int or dimension < 1:
            self._send(500, {"error": "embedding model returned an invalid dimension"})
            return
        if (
            not isinstance(vectors, list)
            or len(vectors) != len(texts)
            or any(
                not isinstance(vector, list)
                or len(vector) != dimension
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in vector
                )
                for vector in vectors
            )
        ):
            self._send(422, {"error": "embedding vector dimension does not match model"})
            return
        self._send(200, {"vectors": vectors})

if __name__ == "__main__":
    print(f"embed on :{PORT} model={MODEL}", file=sys.stderr)
    with ThreadingHTTPServer(("127.0.0.1", PORT), H) as server:
        server.serve_forever()
