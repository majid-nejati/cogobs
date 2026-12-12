from cogobs.l2 import prompt
from cogobs.l2.llm import HttpLLM


def test_template_hash_stable():
    assert prompt.template_hash() == prompt.template_hash()


def test_render_includes_labels():
    assert "V5.1" in prompt.render("x", ["V5.1", "V5.2"])


def test_key_changes_with_prompt_version(monkeypatch, tmp_path):
    a = HttpLLM("u", cache_dir=str(tmp_path), model_id="m")
    k1 = a._key("fa", "x", ["V5.1"])
    monkeypatch.setattr("cogobs.l2.llm.PROMPT_VERSION", "9")
    assert a._key("fa", "x", ["V5.1"]) != k1
