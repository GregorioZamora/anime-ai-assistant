import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Literal

MediaFilter = Literal["anime", "manga", "both"]

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "media_catalog.json"


STOPWORDS = frozenset(
    "a al algo como con de del el en es la las lo los me mi muy o para pero por "
    "que quiero se sin su un una y an and for i in is it me my of on or some "
    "something the to want with".split()
)


def _tokenize(text: str) -> set[str]:
    """Palabras en minúsculas, sin tildes, puntuación ni palabras vacías."""
    normalized = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(c for c in normalized if not unicodedata.combining(c))
    return set(re.findall(r"\w+", plain)) - STOPWORDS


def load_catalog(path: Path = DEFAULT_CATALOG_PATH) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("El catálogo debe ser una lista JSON.")

    extra = path.with_name("media_catalog_extra.json")
    if path == DEFAULT_CATALOG_PATH and extra.exists():
        # Las obras importadas cuentan cuando ya tienen resumen
        entries = json.loads(extra.read_text(encoding="utf-8"))
        raw += [e for e in entries if e.get("synopsis_es", "").strip()]

    spoilers = path.with_name("spoilers.json")
    if path == DEFAULT_CATALOG_PATH and spoilers.exists():
        notes = json.loads(spoilers.read_text(encoding="utf-8"))
        for item in raw:
            item["progress_notes"] = notes.get(item["id"], [])
    return raw


def _matches_media_type(item_type: str, requested: MediaFilter) -> bool:
    if requested == "both":
        return item_type in ("anime", "manga", "both")
    return item_type in (requested, "both")


def search_catalog(
    query: str,
    media_type: MediaFilter = "both",
    limit: int = 3,
    catalog_path: Path = DEFAULT_CATALOG_PATH,
) -> list[dict[str, Any]]:
    terms = _tokenize(query)
    entries = load_catalog(catalog_path)
    scored: list[tuple[int, dict[str, Any]]] = []

    for item in entries:
        if not _matches_media_type(str(item.get("media_type", "")), media_type):
            continue

        haystack = " ".join(
            [
                str(item.get("title_es", "")),
                str(item.get("title_en", "")),
                str(item.get("synopsis_es", "")),
                " ".join(item.get("genres", [])),
                " ".join(item.get("vibe", [])),
            ]
        )

        score = len(terms & _tokenize(haystack))
        if not query.strip() or score > 0:
            scored.append((score, item))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[: max(1, limit)]]


def get_lore_note(
    item_id: str,
    topic: str | None = None,
    catalog_path: Path = DEFAULT_CATALOG_PATH,
) -> dict[str, Any] | None:
    for item in load_catalog(catalog_path):
        if item.get("id") == item_id:
            notes = item.get("lore_notes", {})
            if topic:
                return {"id": item_id, "topic": topic, "note": notes.get(topic)}
            return {"id": item_id, "lore_notes": notes}
    return None