import importlib.util
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "tools" / "fetch_font.py"
    spec = importlib.util.spec_from_file_location("fetch_font", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class _Response:
    def __init__(self, payload: bytes):
        self._payload = payload

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_fetch_extracts_wanted_ttf(tmp_path, monkeypatch):
    fetch_font = _load()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("fonts/Vazirmatn-Regular.ttf", b"fake-font-bytes")
        archive.writestr("README.md", b"ignore")
    payload = buffer.getvalue()
    monkeypatch.setattr(
        fetch_font.urllib.request,
        "urlopen",
        lambda *args, **kwargs: _Response(payload),
    )
    destination = fetch_font.fetch(
        url="https://example.test/font.zip",
        out_dir=tmp_path / "fonts",
        want="Vazirmatn-Regular.ttf",
    )
    assert destination == tmp_path / "fonts" / "Vazirmatn-Regular.ttf"
    assert destination.read_bytes() == b"fake-font-bytes"


def test_main_returns_one_on_failure(monkeypatch, tmp_path):
    fetch_font = _load()

    def boom(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(fetch_font.urllib.request, "urlopen", boom)
    assert fetch_font.main(["--out", str(tmp_path / "fonts")]) == 1
