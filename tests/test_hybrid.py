from app.retrieval.hybrid import hybrid_search, reciprocal_rank_fusion

CHUNKS = [
    {"chunk_id": "a", "title": "A", "text": "magia"},
    {"chunk_id": "b", "title": "B", "text": "vikingos"},
    {"chunk_id": "c", "title": "C", "text": "medicina"},
]


def ids(results: list[dict[str, str]]) -> list[str]:
    return [chunk["chunk_id"] for chunk in results]


def test_item_in_both_rankings_goes_first() -> None:
    assert reciprocal_rank_fusion([["a", "b"], ["b", "c"]])[0] == "b"


def test_works_without_semantic_search() -> None:
    assert ids(hybrid_search("magia", CHUNKS)) == ["a"]


def test_semantic_adds_results_and_drops_weak_ones() -> None:
    fake = lambda query, limit: [("c", 0.8), ("b", 0.1)]
    assert ids(hybrid_search("magia", CHUNKS, fake)) == ["a", "c"]


def test_no_evidence_returns_empty() -> None:
    assert hybrid_search("tractor", CHUNKS, lambda q, n: [("a", 0.1)]) == []
