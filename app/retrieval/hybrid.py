"""Búsqueda híbrida: combina la léxica y la semántica con RRF."""

from collections.abc import Callable

from app.retrieval.lexical import lexical_search

SemanticSearch = Callable[[str, int], list[tuple[str, float]]]


def reciprocal_rank_fusion(rankings: list[list[str]], k: int = 60) -> list[str]:
    """Cada lista suma 1 / (k + posición) a sus elementos."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (k + position)
    return sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))


def hybrid_search(
    query: str,
    chunks: list[dict[str, str]],
    semantic: SemanticSearch | None = None,
    limit: int = 3,
    min_similarity: float = 0.3,
) -> list[dict[str, str]]:
    """Devuelve los fragmentos que sirven como prueba, del mejor al peor."""
    candidates = limit * 2
    rankings = [lexical_search(query, chunks, candidates)]

    if semantic is not None:
        rankings.append(
            [cid for cid, similarity in semantic(query, candidates) if similarity >= min_similarity]
        )

    by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
    ranked = [cid for cid in reciprocal_rank_fusion(rankings) if cid in by_id]
    return [by_id[cid] for cid in ranked[:limit]]
