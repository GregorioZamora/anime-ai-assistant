"""Búsqueda léxica: puntúa fragmentos por palabras en común."""

from app.tools.catalog_tool import _tokenize

# Palabras propias de una pregunta, que no dicen nada del tema (ya sin tildes)
QUESTION_WORDS = frozenset("quien cual cuando donde cuanto hay son esta sobre".split())


def _stem(word: str) -> str:
    """Raíz aproximada: quita plural y vocal de género en palabras largas."""
    if len(word) > 4:
        word = word.removesuffix("s")
    if len(word) > 4 and word[-1] in "aeo":
        word = word[:-1]
    return word


def _terms(text: str) -> set[str]:
    return {_stem(word) for word in _tokenize(text) - QUESTION_WORDS}


def lexical_search(query: str, chunks: list[dict[str, str]], limit: int = 5) -> list[str]:
    """Devuelve los chunk_id ordenados de más a menos coincidencias."""
    terms = _terms(query)
    scored: list[tuple[int, str]] = []

    for chunk in chunks:
        words = _terms(f"{chunk['title']} {chunk['text']}")
        score = len(terms & words)
        if score > 0:
            scored.append((score, chunk["chunk_id"]))

    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    return [chunk_id for _, chunk_id in scored[: max(0, limit)]]
