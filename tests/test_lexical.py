from app.ingestion.chunker import build_chunks
from app.retrieval.lexical import lexical_search
from app.tools.catalog_tool import load_catalog

CHUNKS = [chunk for item in load_catalog() for chunk in build_chunks(item)]


def test_finds_lore_ignoring_accents() -> None:
    assert lexical_search("mana", CHUNKS) == ["frieren-sousou:lore:magic_system"]


def test_title_ranks_matching_chunk_first() -> None:
    results = lexical_search("magia en Frieren", CHUNKS)
    assert results[0] == "frieren-sousou:lore:magic_system"
    assert "frieren-sousou:synopsis" in results


def test_no_match_returns_empty() -> None:
    assert lexical_search("submarinos", CHUNKS) == []
    assert lexical_search("de la", CHUNKS) == []


def test_limit() -> None:
    assert len(lexical_search("Frieren", CHUNKS, limit=1)) == 1


def test_matches_plural_and_gender() -> None:
    assert lexical_search("vikingos", CHUNKS) == ["vinland-saga:lore:themes"]


def test_question_words_do_not_count() -> None:
    assert lexical_search("¿Quién?", CHUNKS) == []
