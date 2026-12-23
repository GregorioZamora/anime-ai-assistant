from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.schemas import ChatRequest, ChatResponse, MediaMetadata

client = TestClient(app)


def test_post_chat_uses_mocked_service(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_generate_chat_reply(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
        captured["payload"] = payload
        captured["model"] = app_settings.llm_model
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
    body = response.json()
    assert body["reply"] == "Respuesta simulada de prueba"
    assert body["metadata"]["source"] == "mock"
    assert isinstance(captured["payload"], ChatRequest)
    assert captured["payload"].media_type == "both"


def test_post_chat_rejects_invalid_payload_before_service(monkeypatch) -> None:
    called = False

    def fail_if_called(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
        nonlocal called
        called = True
        raise AssertionError("No debería llamarse al servicio con payload inválido")

    monkeypatch.setattr("app.main.generate_chat_reply", fail_if_called)

    response = client.post("/chat", json={"message": ""})

    assert response.status_code == 422
    assert called is False