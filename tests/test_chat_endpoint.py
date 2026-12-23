from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.schemas import ChatRequest, ChatResponse

client = TestClient(app)


def test_post_chat_uses_mocked_service(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_generate_chat_reply(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
        captured["payload"] = payload
        captured["model"] = app_settings.llm_model
        return ChatResponse(
            reply="Respuesta simulada de prueba",
            model=app_settings.llm_model,
        )

    # Se parchea en app.main porque ahí es donde chat_endpoint resuelve el nombre
    monkeypatch.setattr("app.main.generate_chat_reply", fake_generate_chat_reply)

    response = client.post(
        "/chat",
        json={"message": "Un thriller corto", "max_recommendations": 2, "genre": "thriller"},
    )

    assert response.status_code == 200
    assert response.json()["reply"] == "Respuesta simulada de prueba"
    assert isinstance(response.json()["model"], str)

    sent_payload = captured["payload"]
    assert isinstance(sent_payload, ChatRequest)
    assert sent_payload.message == "Un thriller corto"
    assert sent_payload.max_recommendations == 2
    assert sent_payload.genre == "thriller"


def test_post_chat_rejects_invalid_payload_before_service(monkeypatch) -> None:
    def should_not_be_called(*args, **kwargs):
        raise AssertionError("El servicio no debería ejecutarse si Pydantic rechaza el JSON")

    monkeypatch.setattr("app.main.generate_chat_reply", should_not_be_called)

    response = client.post(
        "/chat",
        json={"message": "", "max_recommendations": 99},
    )

    assert response.status_code == 422