from fastapi.testclient import TestClient

from app.main import app


def test_home_serves_the_page() -> None:
    response = TestClient(app).get("/")
    assert response.status_code == 200
    assert 'id="question"' in response.text
    assert 'id="liked"' in response.text
