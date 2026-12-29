from app.schemas import RecommendRequest
from app.services.recommend_service import recommend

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
