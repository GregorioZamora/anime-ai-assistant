"""Divide las obras del catálogo en fragmentos citables."""

from typing import Any

# El catálogo guarda los géneros en inglés; la gente pregunta en español
GENRES_ES = {
    "action": "acción", "adventure": "aventuras", "comedy": "comedia",
    "drama": "drama", "fantasy": "fantasía", "horror": "terror",
    "mystery": "misterio", "psychological": "psicológico",
    "sci-fi": "ciencia ficción", "slice of life": "vida cotidiana",
    "sports": "deportes", "supernatural": "sobrenatural", "thriller": "suspense",
}


def build_chunks(item: dict[str, Any]) -> list[dict[str, str]]:
    """Devuelve un fragmento por la sinopsis y otro por cada nota de lore."""

    def make(section: str, text: str) -> dict[str, str]:
        return {
            "chunk_id": f"{item['id']}:{section}",
            "media_id": item["id"],
            "title": item.get("title_es", ""),
            "section": section,
            "language": "es",
            "text": text.strip(),
        }

    synopsis = item.get("synopsis_es", "").strip()
    genres = [GENRES_ES.get(g.lower(), g) for g in item.get("genres", [])]
    if synopsis and genres:
        synopsis += f" Géneros: {', '.join(genres)}."

    sections = [("synopsis", synopsis)]
    for topic, note in item.get("lore_notes", {}).items():
        sections.append((f"lore:{topic}", note))

    return [make(section, text) for section, text in sections if text.strip()]
