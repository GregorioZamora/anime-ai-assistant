from fastapi.testclient import TestClient

from app.main import app
from app.tools.external_catalog import search_external


def test_maps_results_and_excludes_adult_content() -> None:
    def fake(body: dict) -> dict:
        assert "isAdult: false" in body["query"]
        media = {
            "title": {"romaji": "NARUTO", "english": None},
            "type": "MANGA",
            "genres": ["Action"],
            "startDate": {"year": 1999},
            "siteUrl": "https://anilist.co/manga/30011",
        }
        return {"data": {"Page": {"media": [media]}}}

    result = search_external("naruto", fake)[0]
    assert (result["title"], result["media_type"], result["year"]) == ("NARUTO", "manga", 1999)


def test_endpoint_hides_internal_errors(monkeypatch) -> None:
    def broken(title: str) -> list:
        raise OSError("detalle interno")

    monkeypatch.setattr("app.main.search_external", broken)
    response = TestClient(app).get("/external/search", params={"title": "naruto"})
    assert response.status_code == 502
    assert "interno" not in response.text
