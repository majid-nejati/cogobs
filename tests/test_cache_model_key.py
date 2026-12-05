from cogobs.l2.embed_cache import CachedEmbedder
from cogobs.l2.llm import HttpLLM


class E:
    dim = 2

    def __init__(self, model_id):
        self.model_id = model_id

    def embed(self, lang, text):
        return [1.0, 0.0] if self.model_id == "a" else [0.0, 1.0]


def test_embed_cache_separates_models(tmp_path):
    a = CachedEmbedder(E("a"), str(tmp_path))
    b = CachedEmbedder(E("b"), str(tmp_path))

    a.embed("fa", "x")

    assert b.embed("fa", "x") == [0.0, 1.0]
    assert b.calls == 1


def test_llm_cache_key_separates_models(tmp_path):
    a = HttpLLM("http://x", cache_dir=str(tmp_path), model_id="a")
    b = HttpLLM("http://x", cache_dir=str(tmp_path), model_id="b")

    assert a._key("fa", "x", ["V5.1"]) != b._key("fa", "x", ["V5.1"])
