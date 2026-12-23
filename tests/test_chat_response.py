import pytest
from app.config import Settings
from app.schemas import ChatRequest
from app.services.chat_service import generate_chat_reply


def _make_settings(*, llm_api_key: str = "") -> Settings:
    return Settings(
        app_env="development",
        llm_model="gpt-4o-mini",
        llm_provider="openai",
        llm_api_key=llm_api_key,
        prompt_version="v1",
        database_url="postgresql+psycopg://user:pass@localhost:5432/anime_ai",
    )


def test_mock_reply_when_no_api_key() -> None:
    payload = ChatRequest(message="Recomiéndame algo", max_recommendations=2, genre="drama")
    response = generate_chat_reply(payload=payload, app_settings=_make_settings(llm_api_key=""))

    assert response.reply.startswith("[mock]")
    assert response.model == "gpt-4o-mini"


def test_raises_when_api_key_present_but_provider_not_wired() -> None:
    payload = ChatRequest(message="Recomiéndame algo")
    with pytest.raises(NotImplementedError):
        generate_chat_reply(payload=payload, app_settings=_make_settings(llm_api_key="test-key"))