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

    chunks = [make(section, text) for section, text in sections if text.strip()]
    # Hechos posteriores a la premisa: solo para quien ya ha llegado ahí
    for note in item.get("progress_notes", []):
        chunk = make(f"ep{note['episode']}", note["text"])
        chunks.append({**chunk, "episode": note["episode"]})
    return chunks


def visible(chunk: dict[str, Any], progress: dict[str, int] | None = None) -> bool:
    """Sin saber por dónde vas, se oculta todo lo que no sea la premisa."""
    return chunk.get("episode", 0) <= (progress or {}).get(chunk["media_id"], 0)
