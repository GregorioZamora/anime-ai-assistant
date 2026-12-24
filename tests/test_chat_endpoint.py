from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.schemas import ChatRequest, ChatResponse, MediaMetadata

client = TestClient(app)


def test_post_chat_uses_mocked_service(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_generate_chat_reply(
        payload: ChatRequest,
        app_settings: Settings,
        audit_repository=None,
        **kwargs,
    ) -> ChatResponse:
        captured["payload"] = payload
        captured["model"] = app_settings.llm_model
        captured["audit_repository"] = audit_repository
        return ChatResponse(
            reply="Respuesta simulada de prueba",
            model=app_settings.llm_model,
            metadata=MediaMetadata(source="mock", confidence=0.0),
        )

    monkeypatch.setattr("app.main.generate_chat_reply", fake_generate_chat_reply)

    response = client.post(
        "/chat",
        json={"message": "Un thriller corto", "max_recommendations": 2, "genre": "thriller"},
    )

    assert response.status_code == 200
    assert captured["audit_repository"] is not None


def test_post_chat_maps_timeout_to_504(monkeypatch) -> None:
    def fake_timeout(payload: ChatRequest, app_settings: Settings, **kwargs) -> ChatResponse:
        raise TimeoutError("tiempo agotado")

    monkeypatch.setattr("app.main.generate_chat_reply", fake_timeout)

    response = client.post("/chat", json={"message": "Duda lenta"})
    assert response.status_code == 504


def test_post_chat_maps_provider_error_to_502(monkeypatch) -> None:
    def fake_error(payload: ChatRequest, app_settings: Settings, **kwargs) -> ChatResponse:
        raise RuntimeError("fallo upstream")

    monkeypatch.setattr("app.main.generate_chat_reply", fake_error)

    response = client.post("/chat", json={"message": "Duda con fallo"})
    assert response.status_code == 502