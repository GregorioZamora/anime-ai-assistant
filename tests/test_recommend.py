import json

from app.schemas import RecommendRequest
from app.services.recommend_service import TAGS_PATH, recommend
from app.tools.catalog_tool import load_catalog

FAVORITES = ["Hajime no Ippo", "Hunter x Hunter", "haikyuu"]


def test_recommends_without_repeating_favorites() -> None:
    result = recommend(RecommendRequest(liked_titles=FAVORITES))
    titles = [r.title for r in result.recommendations]
    assert result.unknown_titles == []
    assert titles[0] == "Slam Dunk"
    assert not {"Hajime no Ippo", "Hunter x Hunter", "Haikyu!!"} & set(titles)


def test_respects_medium_and_reports_unknown_titles() -> None:
    request = RecommendRequest(liked_titles=["Haikyu", "Naruto"], media_type="manga")
    result = recommend(request)
    assert result.unknown_titles == ["Naruto"]
    assert all(r.media_type == "manga" for r in result.recommendations)


def test_every_work_has_tags() -> None:
    tags = json.loads(TAGS_PATH.read_text(encoding="utf-8"))
    assert {item["id"] for item in load_catalog()} <= set(tags)


def test_taste_beats_genres_and_dark_works_drop() -> None:
    titles = [r.title for r in recommend(RecommendRequest(liked_titles=FAVORITES)).recommendations]
    assert "Berserk" not in titles


def test_desired_vibe_filters_results() -> None:
    result = recommend(RecommendRequest(liked_titles=FAVORITES, desired_vibe=["oscuro"]))
    tags = json.loads(TAGS_PATH.read_text(encoding="utf-8"))
    ids = {item["title_es"]: item["id"] for item in load_catalog()}
    assert result.recommendations
    assert all("oscuro" in tags[ids[r.title]] for r in result.recommendations)


def test_disliked_work_is_never_recommended() -> None:
    request = RecommendRequest(liked_titles=FAVORITES, disliked_titles=["Slam Dunk"])
    assert "Slam Dunk" not in [r.title for r in recommend(request).recommendations]
