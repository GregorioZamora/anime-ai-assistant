import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.tools.catalog_tool import load_catalog
from app.main import app
from app.services.answer_service import ABSTAIN, answer, ask, requested_type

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


def test_respects_requested_media_type() -> None:
    offline = Settings(llm_api_key=None, database_url=None, _env_file=None)
    citations = ask("manga de voleibol o baloncesto", offline).citations
    types = {item["id"]: item["media_type"] for item in load_catalog()}
    assert citations and all(types[c.split(":")[0]] in ("manga", "both") for c in citations)


@pytest.mark.parametrize(
    ("question", "expected"),
    [("Un manga", "manga"), ("animes cortos", "anime"), ("anime o manga", None), ("magia", None)],
)
def test_requested_type(question: str, expected: str | None) -> None:
    assert requested_type(question) == expected


def test_english_questions_get_english_answers() -> None:
    assert answer("What is this?", []).reply.startswith("I don't")
    prompts = []

    def fake(system: str, user: str) -> dict:
        prompts.append(user)
        return {"reply": "An elf.", "citations": [1]}

    answer("Who is the elf?", EVIDENCE, fake)
    answer("¿Quién es la elfa?", EVIDENCE, fake)
    assert "Answer in English" in prompts[0] and "Answer in English" not in prompts[1]
