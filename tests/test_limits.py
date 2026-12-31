from fastapi.testclient import TestClient

from app.config import settings
from app.limits import allow
from app.main import app


def test_window_slides() -> None:
    assert allow("a", 2, 0) and allow("a", 2, 1)
    assert not allow("a", 2, 59)
    assert allow("b", 2, 59)
    assert allow("a", 2, 60)


def test_endpoint_returns_429(monkeypatch) -> None:
    monkeypatch.setattr(settings, "rate_limit_per_minute", 1)
    monkeypatch.setattr("app.main.search_external", lambda title: [])
    client = TestClient(app)
    assert client.get("/external/search", params={"title": "xx"}).status_code == 200
    assert client.get("/external/search", params={"title": "xx"}).status_code == 429


def test_provider_errors_are_not_exposed(monkeypatch) -> None:
    def broken(*args):
        raise RuntimeError("clave secreta incorrecta")

    monkeypatch.setattr("app.main.ask", broken)
    response = TestClient(app).post("/ask", json={"question": "hola"})
    assert response.status_code == 502 and "secreta" not in response.text
