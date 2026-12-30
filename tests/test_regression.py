import json

from app.ingestion.chunker import build_chunks
from app.schemas import AskResponse
from app.services.answer_service import ABSTAIN
from app.tools.catalog_tool import load_catalog
from scripts.regression import CASES, check

CASE = {"abstain": False, "expected": ["a:synopsis"], "language": "es", "media_type": "manga"}
MEDIA = {"a": "manga", "b": "anime"}


def respond(reply: str, *citations: str) -> AskResponse:
    return AskResponse(reply=reply, citations=list(citations), mode="llm")


def test_detects_each_problem() -> None:
    assert check(CASE, respond("Es una historia de un elfo.", "a:synopsis"), MEDIA) == []
    assert check(CASE, respond(ABSTAIN), MEDIA) == ["se abstuvo y había respuesta"]
    assert len(check(CASE, respond("It is about the elf.", "b:synopsis"), MEDIA)) == 3
    assert check({**CASE, "abstain": True}, respond("Invento.", "a:synopsis"), MEDIA)


def test_expected_chunks_exist() -> None:
    ids = {c["chunk_id"] for item in load_catalog() for c in build_chunks(item)}
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    assert {cid for case in cases for cid in case["expected"]} <= ids
