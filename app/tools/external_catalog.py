"""Consulta AniList. Solo lectura: nada de lo que devuelve se guarda."""

import json
import urllib.request
from collections.abc import Callable
from typing import Any

URL = "https://graphql.anilist.co"

# Sin sinopsis ni imágenes: son de terceros y aquí no hacen falta
QUERY = """
query ($search: String) {
  Page(perPage: 5) {
    media(search: $search, isAdult: false) {
      title { romaji english }
      type
      genres
      startDate { year }
      siteUrl
    }
  }
}
"""

Post = Callable[[dict[str, Any]], dict[str, Any]]


def _post(body: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "anime-ai-assistant"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def search_external(title: str, post: Post = _post) -> list[dict[str, Any]]:
    data = post({"query": QUERY, "variables": {"search": title}})
    try:
        return [
            {
                "title": m["title"].get("english") or m["title"]["romaji"],
                "media_type": m["type"].lower(),
                "genres": m.get("genres") or [],
                "year": (m.get("startDate") or {}).get("year"),
                "url": m["siteUrl"],
            }
            for m in data["data"]["Page"]["media"]
        ]
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Respuesta de AniList con formato inesperado") from exc
