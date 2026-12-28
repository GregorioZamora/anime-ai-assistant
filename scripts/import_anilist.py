"""Importa de AniList solo título, tipo y géneros. Los resúmenes los escribes tú.

Uso, desde la raíz del proyecto:  python -m scripts.import_anilist
"""

import json
import re
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "media_catalog_extra.json"

TITLES = {
    "anime": [
        "Fullmetal Alchemist: Brotherhood", "Steins;Gate", "Cowboy Bebop",
        "Death Note", "Mob Psycho 100", "Haikyu!!",
    ],
    "manga": [
        "Berserk", "Vagabond", "One Piece", "20th Century Boys",
        "Chainsaw Man", "Slam Dunk",
    ],
}

QUERY = """
query ($search: String, $type: MediaType) {
  Media(search: $search, type: $type) { title { romaji english } genres }
}
"""

Fetch = Callable[[str, str], dict[str, Any]]


def fetch_media(title: str, media_type: str) -> dict[str, Any]:
    body = {"query": QUERY, "variables": {"search": title, "type": media_type.upper()}}
    request = urllib.request.Request(
        "https://graphql.anilist.co",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "anime-ai-assistant"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))["data"]["Media"]


def build_entry(title: str, media_type: str, media: dict[str, Any]) -> dict[str, Any]:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return {
        "id": f"{slug}-{media_type}",
        "title_es": title,
        "title_en": media["title"].get("english") or media["title"]["romaji"],
        "media_type": media_type,
        "genres": [genre.lower() for genre in media["genres"]],
        "vibe": [],
        "synopsis_es": "",
        "lore_notes": {},
    }


def import_titles(
    titles: dict[str, list[str]], output: Path, fetch: Fetch, pause_s: float = 2.5
) -> list[str]:
    """Añade las obras que falten, sin tocar las existentes. Devuelve las nuevas."""
    entries = json.loads(output.read_text(encoding="utf-8")) if output.exists() else []
    known = {(e["title_es"], e["media_type"]) for e in entries}
    added: list[str] = []

    for media_type, names in titles.items():
        for name in names:
            if (name, media_type) in known:
                continue
            entry = build_entry(name, media_type, fetch(name, media_type))
            entries.append(entry)
            added.append(f"{name} -> {entry['title_en']}")
            output.write_text(
                json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            time.sleep(pause_s)  # AniList limita las peticiones por minuto
    return added


if __name__ == "__main__":
    for line in import_titles(TITLES, OUTPUT, fetch_media):
        print(line)
    print(f"Archivo: {OUTPUT}")
