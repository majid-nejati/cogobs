from cogobs.l2.embed_cache import CachedEmbedder


class _BatchEmbedder:
    dim = 2

    def __init__(self, model_id="batch-v1"):
        self.model_id = model_id
        self.batches = []

    def embed(self, lang, text):
        raise AssertionError("batch embedding should be used")

    def embed_many(self, lang, texts):
        self.batches.append((lang, list(texts)))
        return [[float(len(text)), 1.0] for text in texts]


def test_cached_embedder_batches_misses_and_reuses_cached_vectors(tmp_path):
    inner = _BatchEmbedder()
    embedder = CachedEmbedder(inner, tmp_path)

    first = embedder.embed_many("fa", ["a", "bb", "a"])
    second = embedder.embed_many("fa", ["a", "ccc"])

    assert first[0] == first[2]
    assert second[0] == first[0]
    assert inner.batches == [("fa", ["a", "bb"]), ("fa", ["ccc"])]
    assert embedder.calls == 3
    assert embedder.hits == 2


def test_model_id_separates_cached_embeddings(tmp_path):
    cache_dir = tmp_path / "cache"
    first_inner = _BatchEmbedder("model-v1")
    first_embedder = CachedEmbedder(first_inner, cache_dir)
    first_embedder.embed_many("fa", ["same text"])

    second_inner = _BatchEmbedder("model-v2")
    second_embedder = CachedEmbedder(second_inner, cache_dir)
    second_embedder.embed_many("fa", ["same text"])

    assert first_inner.batches == [("fa", ["same text"])]
    assert second_inner.batches == [("fa", ["same text"])]
    assert second_embedder.hits == 0
