"""Búsqueda léxica: puntúa fragmentos por palabras en común."""

from app.tools.catalog_tool import _tokenize


def lexical_search(query: str, chunks: list[dict[str, str]], limit: int = 5) -> list[str]:
    """Devuelve los chunk_id ordenados de más a menos coincidencias."""
    terms = _tokenize(query)
    scored: list[tuple[int, str]] = []

    for chunk in chunks:
        words = _tokenize(f"{chunk['title']} {chunk['text']}")
        score = len(terms & words)
        if score > 0:
            scored.append((score, chunk["chunk_id"]))

    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    return [chunk_id for _, chunk_id in scored[: max(0, limit)]]
