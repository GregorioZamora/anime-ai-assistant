"""Recomienda obras parecidas a las que ya te gustan, según sus géneros."""

import re
from collections import Counter
from typing import Any

from app.ingestion.chunker import GENRES_ES
from app.schemas import MediaRecommendation, RecommendRequest, RecommendResponse
from app.tools.catalog_tool import load_catalog


def normalize(title: str) -> str:
    """'Haikyuu' y 'Haikyu!!' deben ser la misma obra."""
    letters = re.sub(r"[^a-z0-9]", "", title.lower())
    return re.sub(r"(.)\1+", r"\1", letters)


def _genres(item: dict[str, Any]) -> set[str]:
    return {genre.lower() for genre in item.get("genres", [])}


def recommend(
    request: RecommendRequest, catalog: list[dict[str, Any]] | None = None
) -> RecommendResponse:
    catalog = load_catalog() if catalog is None else catalog
    by_title = {
        normalize(item[key]): item
        for item in catalog
        for key in ("title_es", "title_en")
        if item.get(key)
    }
    liked, unknown = [], []
    for title in request.liked_titles:
        item = by_title.get(normalize(title))
        liked.append(item) if item else unknown.append(title)

    # Compartir un género poco común dice más que compartir uno muy repetido
    frequency = Counter(genre for item in catalog for genre in _genres(item))
    liked_ids = {item["id"] for item in liked}
    scored = []
    for item in catalog:
        media = item.get("media_type", "both")
        wrong_medium = request.media_type != "both" and media not in (request.media_type, "both")
        if item["id"] in liked_ids or wrong_medium:
            continue
        score, shared, closest = 0.0, set(), []
        for favorite in liked:
            common = _genres(item) & _genres(favorite)
            if common:
                points = sum(1 / frequency[g] for g in common)
                score += points
                shared |= common
                closest.append((points, favorite["title_es"]))
        if score:
            scored.append((score, item, shared, max(closest)[1]))

    scored.sort(key=lambda entry: (-entry[0], entry[1]["title_es"]))
    recommendations = []
    for _, item, shared, favorite in scored[: request.max_recommendations]:
        themes = [GENRES_ES.get(g, g) for g in sorted(shared, key=lambda g: (frequency[g], g))]
        media = item.get("media_type", "both")
        if media == "both":
            media = "anime" if request.media_type == "both" else request.media_type
        recommendations.append(
            MediaRecommendation(
                title=item["title_es"],
                media_type=media,
                reason=f"Se parece a {favorite}: comparte {', '.join(themes[:3])}.",
                matched_themes=themes[:5],
            )
        )
    return RecommendResponse(recommendations=recommendations, unknown_titles=unknown)
