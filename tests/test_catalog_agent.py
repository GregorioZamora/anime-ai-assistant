from pathlib import Path
import json

from app.tools import catalog_tool
from app.services.catalog_agent import run_catalog_reader


def test_agent_uses_search_catalog_and_respects_media_type(tmp_path: Path, monkeypatch) -> None:
    catalog_file = tmp_path / "media_catalog.json"
    catalog_file.write_text(
        json.dumps(
            [
                {
                    "id": "frieren-sousou",
                    "title_es": "Frieren: Más allá del final del viaje",
                    "title_en": "Frieren: Beyond Journey's End",
                    "media_type": "both",
                    "genres": ["fantasy", "drama"],
                    "vibe": ["melancholic", "slow-burn"],
                    "synopsis_es": "Una elfa maga tras el Rey Demonio.",
                    "lore_notes": {"magic_system": "Maná e imaginación."},
                }
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(catalog_tool, "DEFAULT_CATALOG_PATH", catalog_file)

    result = run_catalog_reader("melancholic fantasy", media_type="anime", limit=2)
    assert result.tool_used == "search_catalog"
    assert len(result.items) == 1
    assert result.items[0]["id"] == "frieren-sousou"