"""Divide las obras del catálogo en fragmentos citables."""

from typing import Any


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

    sections = [("synopsis", item.get("synopsis_es", ""))]
    for topic, note in item.get("lore_notes", {}).items():
        sections.append((f"lore:{topic}", note))

    return [make(section, text) for section, text in sections if text.strip()]
