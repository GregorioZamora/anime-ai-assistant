"""Guarda en PostgreSQL los fragmentos del catálogo con sus embeddings."""

from collections.abc import Callable
from typing import Any

import psycopg

from app.config import settings
from app.ingestion.chunker import build_chunks
from app.retrieval.embeddings import embed
from app.tools.catalog_tool import load_catalog

UPSERT = """
INSERT INTO chunks (chunk_id, media_id, title, section, language, text, embedding)
VALUES (%(chunk_id)s, %(media_id)s, %(title)s, %(section)s, %(language)s,
        %(text)s, %(embedding)s::vector)
ON CONFLICT (chunk_id) DO UPDATE SET
    title = EXCLUDED.title,
    text = EXCLUDED.text,
    embedding = EXCLUDED.embedding
"""


def ingest(
    items: list[dict[str, Any]],
    conn: psycopg.Connection,
    embed_text: Callable[[str], list[float]],
) -> int:
    """Sincroniza la tabla con el catálogo y devuelve cuántos fragmentos hay."""
    chunks = [chunk for item in items for chunk in build_chunks(item)]
    # Primero los embeddings: si OpenAI falla, la tabla no se toca
    rows = [
        {**c, "embedding": str(embed_text(f"{c['title']}. {c['text']}"))}
        for c in chunks
    ]

    with conn.cursor() as cur:
        for row in rows:
            cur.execute(UPSERT, row)
        cur.execute(
            "DELETE FROM chunks WHERE NOT (chunk_id = ANY(%s))",
            ([c["chunk_id"] for c in chunks],),
        )
    return len(rows)


def main() -> None:
    if not settings.database_url or not settings.llm_api_key:
        raise SystemExit("Configura DATABASE_URL y LLM_API_KEY en .env")

    with psycopg.connect(settings.database_url) as conn:
        total = ingest(load_catalog(), conn, lambda text: embed(text, settings))
    print(f"{total} fragmentos guardados")


if __name__ == "__main__":
    main()
