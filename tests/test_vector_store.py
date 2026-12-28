"""Necesita la base de datos: docker compose up -d. Si no está, se omite."""

import psycopg
import pytest

from app.ingestion.ingest import ingest
from app.retrieval.semantic import semantic_search

URL = "postgresql://postgres:postgres@localhost:5432/anime_ai"


def vector(position: int) -> list[float]:
    return [1.0 if i == position else 0.0 for i in range(1536)]


def test_ingest_and_search() -> None:
    try:
        conn = psycopg.connect(URL, connect_timeout=2)
    except psycopg.OperationalError:
        pytest.skip("PostgreSQL no está disponible")

    item = {"id": "demo", "title_es": "Demo", "synopsis_es": "Uno", "lore_notes": {"a": "Dos"}}
    fake = lambda text: vector(1 if "Dos" in text else 0)
    try:
        with conn.cursor() as cur:
            # Tabla temporal: oculta la real y desaparece al cerrar
            cur.execute("CREATE TEMP TABLE chunks (LIKE public.chunks INCLUDING ALL)")
        assert ingest([item], conn, fake) == 2
        assert semantic_search(vector(1), conn, 1) == [("demo:lore:a", 1.0)]

        del item["lore_notes"]
        assert ingest([item], conn, fake) == 1
        assert [row[0] for row in semantic_search(vector(0), conn)] == ["demo:synopsis"]
    finally:
        conn.rollback()
        conn.close()
