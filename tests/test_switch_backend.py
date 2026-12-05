from cogobs.l2.backends import BackendUnavailable
from tools import switch_backend


def _setup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    base = config_dir / "base.yaml"
    base.write_text(
        "backend:\n"
        "  embedder: http\n"
        "  llm: http\n"
        "  embed_url: http://embed/service\n"
        "  llm_url: http://llm/classify\n"
        "  embed_model_id: embed-v1\n"
        "  llm_model_id: llm-v1\n"
        "  health_url: http://embed/health\n"
        "  llm_health_url: http://llm/health\n",
        encoding="utf-8",
    )
    (config_dir / "dev.yaml").write_text("extends: base.yaml\n", encoding="utf-8")
    config = {
        "backend": {
            "embedder": "http",
            "llm": "http",
            "embed_url": "http://embed/service",
            "llm_url": "http://llm/classify",
            "embed_model_id": "embed-v1",
            "llm_model_id": "llm-v1",
            "health_url": "http://embed/health",
            "llm_health_url": "http://llm/health",
            "embed_dim": 8,
        }
    }
    monkeypatch.setattr(switch_backend, "load_cfg", lambda _: config)
    return base, config


def test_mock_switch_updates_config_and_records_fingerprint(tmp_path, monkeypatch):
    base, config = _setup(tmp_path, monkeypatch)
    checked = []
    written = []
    monkeypatch.setattr(switch_backend, "check", lambda cfg: checked.append(cfg))
    monkeypatch.setattr(
        switch_backend,
        "write",
        lambda cfg, embed_model, llm_model: written.append(
            (cfg, embed_model, llm_model)
        )
        or "fingerprint-1",
    )

    assert switch_backend.main(["mock"]) == 0

    assert "  embedder: anchor" in base.read_text(encoding="utf-8")
    assert "  llm: mock" in base.read_text(encoding="utf-8")
    assert checked == [config]
    assert written == [(config, "embed-v1", "llm-v1")]


def test_real_switch_keeps_config_unchanged_if_health_fails(tmp_path, monkeypatch):
    base, _ = _setup(tmp_path, monkeypatch)
    original = base.read_text(encoding="utf-8")
    monkeypatch.setattr(
        switch_backend,
        "check",
        lambda _: (_ for _ in ()).throw(BackendUnavailable("unreachable")),
    )
    monkeypatch.setattr(
        switch_backend,
        "write",
        lambda *_: (_ for _ in ()).throw(AssertionError("must not fingerprint")),
    )

    assert switch_backend.main(["real"]) == 1
    assert base.read_text(encoding="utf-8") == original


def test_invalid_mode_returns_usage_error():
    assert switch_backend.main(["invalid"]) == 2


def test_config_update_requires_expected_backend_keys():
    try:
        switch_backend._updated_config_text("backend:\n  embedder: http\n", "mock")
    except ValueError as error:
        assert "backend.llm" in str(error)
    else:
        raise AssertionError("missing backend.llm should fail")
