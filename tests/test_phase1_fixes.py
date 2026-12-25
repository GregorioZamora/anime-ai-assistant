import pytest

from app.repositories.audit_repository import PostgresAuditRepository
from app.schemas import ChatRequest
from app.services.chat_service import _build_metadata_from_llm, _call_llm_provider
from app.config import Settings
from app.tools.catalog_tool import search_catalog


def test_audit_repository_accepts_sqlalchemy_url() -> None:
    repo = PostgresAuditRepository("postgresql+psycopg://u:p@localhost/db")
    assert repo.database_url == "postgresql://u:p@localhost/db"


@pytest.mark.parametrize("query", ["de", "quiero algo de terror"])
def test_search_ignores_stopwords(query: str) -> None:
    assert search_catalog(query) == []


def test_search_ignores_punctuation_and_accents() -> None:
    assert search_catalog("¿magia? ¡demonio!")[0]["id"] == "frieren-sousou"
    assert search_catalog("evolucion")[0]["id"] == "vinland-saga"


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, 0.0), ("alta", 0.0), ("nan", 0.0), (90, 1.0), (-1, 0.0), (0.4, 0.4)],
)
def test_confidence_is_normalized(value: object, expected: float) -> None:
    meta = _build_metadata_from_llm({"confidence": value}, ChatRequest(message="x"), "h")
    assert meta.confidence == expected


def test_malformed_lists_are_ignored() -> None:
    meta = _build_metadata_from_llm({"recommendations": 5}, ChatRequest(message="x"), "h")
    assert meta.recommendations == []


def test_non_object_llm_response_is_rejected() -> None:
    with pytest.raises(ValueError):
        _call_llm_provider(
            ChatRequest(message="x"), Settings(), "h", llm_caller=lambda *_: []
        )
