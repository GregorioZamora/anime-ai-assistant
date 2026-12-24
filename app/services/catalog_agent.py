from dataclasses import dataclass
from typing import Any, Literal

from app.tools.catalog_tool import get_lore_note, search_catalog

MediaFilter = Literal["anime", "manga", "both"]


@dataclass(frozen=True)
class AgentReadResult:
    tool_used: str
    items: list[dict[str, Any]]
    lore_note: dict[str, Any] | None = None


def run_catalog_reader(
    query: str,
    media_type: MediaFilter = "both",
    item_id: str | None = None,
    lore_topic: str | None = None,
    limit: int = 3,
) -> AgentReadResult:
    if item_id:
        note = get_lore_note(item_id=item_id, topic=lore_topic)
        return AgentReadResult(
            tool_used="get_lore_note",
            items=[],
            lore_note=note,
        )

    matches = search_catalog(query=query, media_type=media_type, limit=limit)
    return AgentReadResult(
        tool_used="search_catalog",
        items=matches,
        lore_note=None,
    )