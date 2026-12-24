from app.tools.catalog_tool import get_lore_note, search_catalog


def test_search_catalog_filters_by_query_and_media_type() -> None:
    results = search_catalog("melancholic fantasy", media_type="anime", limit=2)
    assert len(results) >= 1
    assert results[0]["id"] == "frieren-sousou"


def test_get_lore_note_returns_expected_topic() -> None:
    note = get_lore_note("monster-urasawa", topic="setting")
    assert note is not None
    assert "Europa" in str(note["note"])


def test_get_lore_note_returns_none_for_unknown_id() -> None:
    assert get_lore_note("no-existe") is None