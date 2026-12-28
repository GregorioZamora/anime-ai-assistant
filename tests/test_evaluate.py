import json

from app.ingestion.chunker import build_chunks
from app.tools.catalog_tool import load_catalog
from scripts.evaluate import QUESTIONS, evaluate


def test_expected_chunks_exist() -> None:
    ids = {c["chunk_id"] for item in load_catalog() for c in build_chunks(item)}
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    assert {cid for case in cases for cid in case["expected"]} <= ids


def test_counts_hits_and_abstentions() -> None:
    chunks = [{"chunk_id": "a", "title": "A", "text": "magia"}]
    cases = [{"question": "magia", "expected": ["a"]}, {"question": "tractor", "expected": []}]
    result = evaluate(cases, chunks)
    assert (result["hits"], result["first"], result["abstained"]) == (1, 1, 1)
    assert result["failures"] == []
