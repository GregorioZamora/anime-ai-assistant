"""Búsqueda semántica: los fragmentos con el vector más parecido."""

import psycopg

SEARCH = """
SELECT chunk_id, 1 - (embedding <=> %(vector)s::vector) AS similarity
FROM chunks
ORDER BY embedding <=> %(vector)s::vector
LIMIT %(limit)s
"""


def semantic_search(
    query_vector: list[float], conn: psycopg.Connection, limit: int = 5
) -> list[tuple[str, float]]:
    """Devuelve pares (chunk_id, similitud) de más a menos parecido."""
    with conn.cursor() as cur:
        cur.execute(SEARCH, {"vector": str(query_vector), "limit": limit})
        return cur.fetchall()
