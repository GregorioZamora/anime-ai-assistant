"""Prueba varios valores de MIN_SIMILARITY con las preguntas de evaluación.

Uso:  python -m scripts.calibrate   (necesita la ingesta hecha)
"""

import json
from functools import cache

import psycopg

from app.config import settings
from app.ingestion.chunker import build_chunks, visible
from app.retrieval.embeddings import embed
from app.retrieval.semantic import semantic_search
from app.tools.catalog_tool import load_catalog
from scripts.evaluate import QUESTIONS, evaluate

THRESHOLDS = [n / 100 for n in range(30, 72, 2)]


def main() -> None:
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    chunks = [c for item in load_catalog() for c in build_chunks(item) if visible(c)]

    with psycopg.connect(settings.database_url, connect_timeout=3) as conn:

        @cache  # cada pregunta se calcula una sola vez
        def semantic(query: str, limit: int) -> list[tuple[str, float]]:
            return semantic_search(embed(query, settings), conn, limit + 20)

        print("Similitud del mejor fragmento (SÍ = tiene respuesta):")
        for case in cases:
            best = semantic(case["question"], 6)
            label = "SÍ" if case["expected"] else "NO"
            print(f"  {label}  {best[0][1] if best else 0:.3f}  {case['question']}")

        print("\nUmbral  Encontradas  Primeras  Abstenciones")
        for value in THRESHOLDS:
            r = evaluate(cases, chunks, semantic, value)
            print(
                f"{value:.2f}    {r['hits']}/{r['answerable']}        "
                f"{r['first']}/{r['answerable']}     {r['abstained']}/{r['unanswerable']}"
            )


if __name__ == "__main__":
    main()
