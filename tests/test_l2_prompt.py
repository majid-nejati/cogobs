from cogobs.l2 import prompt


def test_render_includes_labels_and_text():
    out = prompt.render("hello world", ["V1.1", "V2.1"])
    assert "V1.1, V2.1" in out
    assert "hello world" in out
    assert "scores" in out


def test_template_hash_is_stable():
    assert prompt.template_hash() == prompt.template_hash()
    assert len(prompt.template_hash()) == 12


def test_prompt_version_locked():
    assert prompt.PROMPT_VERSION == "1"
