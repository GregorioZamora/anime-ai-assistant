"""Mide la búsqueda con preguntas de respuesta conocida.

Uso:  python -m scripts.evaluate              (solo léxica, sin coste)
      python -m scripts.evaluate --semantic   (híbrida: necesita clave e ingesta)
      Añade --en para usar las preguntas en inglés.
"""

import json
import sys
from pathlib import Path
from typing import Any

from app.config import settings
from app.ingestion.chunker import build_chunks, visible
from app.retrieval.embeddings import embed
from app.retrieval.hybrid import SemanticSearch, hybrid_search
from app.tools.catalog_tool import load_catalog

QUESTIONS = Path(__file__).resolve().parents[1] / "eval" / "questions.json"


def evaluate(
    cases: list[dict[str, Any]],
    chunks: list[dict[str, str]],
    semantic: SemanticSearch | None = None,
    min_similarity: float = settings.min_similarity,
) -> dict[str, Any]:
    """Acierto: sale algún fragmento esperado; o nada, si no hay respuesta."""
    hits = first = abstained = 0
    failures = []
    for case in cases:
        expected = set(case["expected"])
        results = hybrid_search(
            case["question"], chunks, semantic, min_similarity=min_similarity
        )
        found = [c["chunk_id"] for c in results]
        if expected:
            ok = bool(expected & set(found))
            hits += ok
            first += bool(found) and found[0] in expected
        else:
            ok = not found
            abstained += ok
        if not ok:
            failures.append((case["question"], found))

    answerable = sum(1 for case in cases if case["expected"])
    return {
        "answerable": answerable,
        "hits": hits,
        "first": first,
        "unanswerable": len(cases) - answerable,
        "abstained": abstained,
        "failures": failures,
    }


def main() -> None:
    chunks = [c for item in load_catalog() for c in build_chunks(item) if visible(c)]
    semantic = None
    if "--semantic" in sys.argv:
        if not settings.llm_api_key or not settings.database_url:
            raise SystemExit("Configura LLM_API_KEY y DATABASE_URL en .env")
        import psycopg

        from app.retrieval.semantic import semantic_search

        def semantic(query: str, limit: int) -> list[tuple[str, float]]:
            # Sin capturar errores: un fallo no debe pasar por un mal resultado
            with psycopg.connect(settings.database_url, connect_timeout=3) as conn:
                # Margen para los fragmentos ocultos, que se descartan después
                return semantic_search(embed(query, settings), conn, limit + 20)

    path = QUESTIONS.with_name("questions_en.json") if "--en" in sys.argv else QUESTIONS
    r = evaluate(json.loads(path.read_text(encoding="utf-8")), chunks, semantic)
    print(f"Encontrado entre los 3 primeros: {r['hits']}/{r['answerable']}")
    print(f"Encontrado en primer lugar:      {r['first']}/{r['answerable']}")
    print(f"Abstenciones correctas:          {r['abstained']}/{r['unanswerable']}")
    for question, found in r["failures"]:
        print(f"FALLA: {question} -> {found or 'nada'}")


if __name__ == "__main__":
    main()
