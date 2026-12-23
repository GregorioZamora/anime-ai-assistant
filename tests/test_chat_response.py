import pytest

from app.config import Settings
from app.schemas import ChatRequest
from app.services.chat_service import generate_chat_reply


def _make_settings(api_key: str | None = None, model: str = "test-model") -> Settings:
    return Settings(llm_api_key=api_key, llm_model=model, _env_file=None)


def test_mock_reply_when_no_api_key() -> None:
    payload = ChatRequest(
        message="Un thriller corto",
        media_type="manga",
        liked_titles=["Monster"],
        genre="thriller",
        max_recommendations=2,
    )
    app_settings = _make_settings(api_key=None)

    result = generate_chat_reply(payload=payload, app_settings=app_settings)

    assert result.reply.startswith("[mock]")
    assert result.model == "test-model"
    assert result.metadata is not None
    assert result.metadata.source == "mock"
    assert result.metadata.confidence == 0.0
    assert result.metadata.input_hash is not None
    assert len(result.metadata.input_hash) == 64


def test_raises_when_api_key_present_but_provider_not_wired() -> None:
    payload = ChatRequest(message="Recomiéndame un anime")
    app_settings = _make_settings(api_key="fake-key")

    with pytest.raises(NotImplementedError):
        generate_chat_reply(payload=payload, app_settings=app_settings)