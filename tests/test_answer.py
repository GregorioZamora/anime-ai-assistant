import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.services.answer_service import ABSTAIN, answer

EVIDENCE = [{"chunk_id": "a:synopsis", "title": "A", "text": "Una elfa."}]


def test_abstains_without_calling_the_llm() -> None:
    def fail(system: str, user: str) -> dict:
        raise AssertionError("no debe llamarse")

    assert answer("?", [], fail).reply == ABSTAIN


def test_keeps_only_valid_citations() -> None:
    fake = lambda s, u: {"reply": "Es una elfa.", "citations": ["a:synopsis", "inventada"]}
    assert answer("?", EVIDENCE, fake).citations == ["a:synopsis"]


def test_abstains_when_no_citation_is_valid() -> None:
    fake = lambda s, u: {"reply": "Invento.", "citations": ["inventada"]}
    assert answer("?", EVIDENCE, fake).reply == ABSTAIN


def test_malformed_llm_response_is_rejected() -> None:
    with pytest.raises(ValueError):
        answer("?", EVIDENCE, lambda s, u: {"reply": "x"})


def test_ask_endpoint_offline(monkeypatch) -> None:
    offline = Settings(llm_api_key=None, database_url=None, _env_file=None)
    monkeypatch.setattr("app.main.settings", offline)
    client = TestClient(app)

    found = client.post("/ask", json={"question": "¿Cómo funciona el maná?"}).json()
    assert found["citations"] == ["frieren-sousou:lore:magic_system"]

    unknown = client.post("/ask", json={"question": "tractores"}).json()
    assert unknown["reply"] == ABSTAIN and unknown["citations"] == []


@pytest.mark.parametrize("citation", [1, "1", "[1]", "a:synopsis"])
def test_accepts_numbered_citations(citation: object) -> None:
    fake = lambda s, u: {"reply": "Es una elfa.", "citations": [citation]}
    assert answer("?", EVIDENCE, fake).citations == ["a:synopsis"]
