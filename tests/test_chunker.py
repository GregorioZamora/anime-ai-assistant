from app.ingestion.chunker import build_chunks
from app.tools.catalog_tool import load_catalog

ITEM = {"id": "demo", "synopsis_es": " Una sinopsis. ", "lore_notes": {"magia": "Usa maná."}}


def test_one_chunk_per_section() -> None:
    chunks = build_chunks(ITEM)
    assert [c["chunk_id"] for c in chunks] == ["demo:synopsis", "demo:lore:magia"]
    assert chunks[0]["text"] == "Una sinopsis."


def test_is_stable() -> None:
    assert build_chunks(ITEM) == build_chunks(ITEM)


def test_empty_texts_are_skipped() -> None:
    assert build_chunks({"id": "x", "synopsis_es": "  ", "lore_notes": {"a": ""}}) == []


def test_catalog_ids_are_unique() -> None:
    ids = [c["chunk_id"] for item in load_catalog() for c in build_chunks(item)]
    assert ids and len(ids) == len(set(ids))


def test_synopsis_includes_genres_in_spanish() -> None:
    chunk = build_chunks({**ITEM, "genres": ["sports", "drama"]})[0]
    assert chunk["text"] == "Una sinopsis. Géneros: deportes, drama."
