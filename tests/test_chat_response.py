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


def test_llm_reply_when_api_key_present_with_fake_caller() -> None:
    payload = ChatRequest(message="Recomiéndame un anime")
    app_settings = _make_settings(api_key="fake-key")

    def fake_ok_caller(req: ChatRequest, s: Settings, input_hash: str) -> dict:
        return {
            "reply": "Te recomiendo Frieren.",
            "metadata": {
                "intent": "recommend",
                "language": "es",
                "confidence": 0.9,
                "recommendations": [
                    {
                        "title": "Frieren",
                        "media_type": "anime",
                        "reason": "Fantasía reflexiva de altísima calidad.",
                        "matched_themes": ["fantasía", "aventura"],
                    }
                ],
            },
        }

    response = generate_chat_reply(
        payload=payload,
        app_settings=app_settings,
        llm_caller=fake_ok_caller,
    )

    assert response.reply == "Te recomiendo Frieren."
    assert response.model == app_settings.llm_model
    assert response.metadata is not None
    assert response.metadata.source == "llm"
    assert len(response.metadata.recommendations) == 1
    assert response.metadata.recommendations[0].title == "Frieren"


def test_raises_when_api_key_present_and_provider_fails() -> None:
    payload = ChatRequest(message="Recomiéndame un anime")
    app_settings = _make_settings(api_key="fake-key")

    def fake_bad_caller(req: ChatRequest, s: Settings, input_hash: str) -> dict:
        return {"metadata": {}}  # falta 'reply'

    with pytest.raises(ValueError, match="reply"):
        generate_chat_reply(
            payload=payload,
            app_settings=app_settings,
            llm_caller=fake_bad_caller,
        )