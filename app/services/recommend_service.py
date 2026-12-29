"""Recomienda obras parecidas a las que ya te gustan, según sus géneros."""

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from app.ingestion.chunker import GENRES_ES
from app.schemas import MediaRecommendation, RecommendRequest, RecommendResponse
from app.tools.catalog_tool import load_catalog

# Rasgos puestos a mano: lo que los géneros no cuentan (tono, qué engancha)
TAGS_PATH = Path(__file__).resolve().parents[2] / "data" / "tags.json"
TAG_WEIGHT = 0.5
DISLIKE_WEIGHT = 0.25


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
    tags = {k: set(v) for k, v in json.loads(TAGS_PATH.read_text(encoding="utf-8")).items()}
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
    disliked = []
    for title in request.disliked_titles:
        item = by_title.get(normalize(title))
        disliked.append(item) if item else unknown.append(title)
    excluded = {item["id"] for item in liked + disliked}
    wanted = {vibe.strip().lower() for vibe in request.desired_vibe if vibe.strip()}
    scored = []
    for item in catalog:
        media = item.get("media_type", "both")
        wrong_medium = request.media_type != "both" and media not in (request.media_type, "both")
        # Si pides un ambiente, solo valen las obras que lo tienen
        missing_vibe = bool(wanted) and not wanted & tags.get(item["id"], set())
        if item["id"] in excluded or wrong_medium or missing_vibe:
            continue
        score, closest = 0.0, []
        for favorite in liked:
            common = _genres(item) & _genres(favorite)
            traits = tags.get(item["id"], set()) & tags.get(favorite["id"], set())
            if common or traits:
                points = sum(1 / frequency[g] for g in common) + TAG_WEIGHT * len(traits)
                score += points
                closest.append((points, favorite["title_es"], common, traits))
        # Algo oscuro baja puestos si ninguna de tus favoritas lo es
        if "oscuro" in tags.get(item["id"], set()) - wanted and not any(
            "oscuro" in tags.get(favorite["id"], set()) for favorite in liked
        ):
            score *= 0.5
        for rejected in disliked:
            score -= DISLIKE_WEIGHT * len(
                tags.get(item["id"], set()) & tags.get(rejected["id"], set())
            )
        if score > 0:
            # El motivo habla solo de la favorita que más se le parece
            best = max(closest, key=lambda entry: entry[0])
            scored.append((score, item, best))

    scored.sort(key=lambda entry: (-entry[0], entry[1]["title_es"]))
    recommendations = []
    for _, item, (_, favorite, shared, traits) in scored[: request.max_recommendations]:
        genres = sorted(shared, key=lambda g: (frequency[g], g))
        themes = sorted(traits) + [GENRES_ES.get(g, g) for g in genres]
        media = item.get("media_type", "both")
        if media == "both":
            media = "anime" if request.media_type == "both" else request.media_type
        recommendations.append(
            MediaRecommendation(
                title=item["title_es"],
                media_type=media,
                reason=f"Se parece a {favorite}: coincide en {', '.join(themes[:3])}.",
                matched_themes=themes[:5],
            )
        )
    return RecommendResponse(recommendations=recommendations, unknown_titles=unknown)
