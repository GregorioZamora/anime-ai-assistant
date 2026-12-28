import pytest

from app.config import Settings
from app.retrieval.embeddings import cosine_similarity, embed


def test_cosine_similarity() -> None:
    assert cosine_similarity([1, 0], [2, 0]) == pytest.approx(1.0)
    assert cosine_similarity([1, 0], [0, 1]) == 0.0
    assert cosine_similarity([0, 0], [1, 1]) == 0.0


def test_different_lengths_are_rejected() -> None:
    with pytest.raises(ValueError):
        cosine_similarity([1], [1, 2])


def test_embed_reads_the_vector() -> None:
    def fake_post(url, headers, body, timeout):
        assert body["input"] == "hola"
        return {"data": [{"embedding": [0.1, 0.2]}]}

    assert embed("hola", Settings(llm_api_key="falsa"), fake_post) == [0.1, 0.2]


def test_embed_requires_key() -> None:
    with pytest.raises(RuntimeError):
        embed("hola", Settings(llm_api_key=None))


def test_embed_rejects_malformed_response() -> None:
    with pytest.raises(ValueError):
        embed("hola", Settings(llm_api_key="falsa"), lambda *_: {})


def test_embed_uses_configured_provider() -> None:
    def fake_post(url, headers, body, timeout):
        assert url == "http://localhost:11434/v1/embeddings"
        assert body["model"] == "bge-m3"
        return {"data": [{"embedding": [1.0]}]}

    settings = Settings(
        llm_api_key="ollama",
        llm_base_url="http://localhost:11434/v1/",
        embedding_model="bge-m3",
    )
    assert embed("hola", settings, fake_post) == [1.0]
