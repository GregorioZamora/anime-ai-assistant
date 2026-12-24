import pytest

from app.config import Settings
from app.repositories.audit_repository import AuditRecord, NoOpAuditRepository, PostgresAuditRepository
from app.schemas import ChatRequest
from app.services.chat_service import generate_chat_reply


class FakeAuditRepository:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []

    def record(self, entry: AuditRecord) -> None:
        self.records.append(entry)


def test_audit_records_ok_on_mock() -> None:
    repo = FakeAuditRepository()
    settings = Settings(llm_api_key=None, llm_model="test-model", _env_file=None)
    payload = ChatRequest(message="Recomienda un anime", media_type="anime")

    generate_chat_reply(payload=payload, app_settings=settings, audit_repository=repo)

    assert len(repo.records) == 1
    entry = repo.records[0]
    assert entry.status == "ok"
    assert entry.source == "mock"
    assert entry.media_type == "anime"
    assert entry.latency_ms >= 0
    assert len(entry.input_hash) == 64


def test_audit_records_error_when_provider_raises() -> None:
    repo = FakeAuditRepository()
    settings = Settings(llm_api_key="fake-key", llm_model="test-model", _env_file=None)
    payload = ChatRequest(message="Duda de lore")

    def fake_failing_caller(req: ChatRequest, s: Settings, input_hash: str) -> dict:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        generate_chat_reply(
            payload=payload,
            app_settings=settings,
            audit_repository=repo,
            llm_caller=fake_failing_caller,
        )

    assert len(repo.records) == 1
    assert repo.records[0].status == "error"
    assert repo.records[0].error_code == "RuntimeError"
    assert repo.records[0].source == "llm"


def test_audit_records_timeout_when_provider_times_out() -> None:
    repo = FakeAuditRepository()
    settings = Settings(llm_api_key="fake-key", llm_model="test-model", _env_file=None)
    payload = ChatRequest(message="Duda lenta")

    def fake_timeout_caller(req: ChatRequest, s: Settings, input_hash: str) -> dict:
        raise TimeoutError("timeout simulado")

    with pytest.raises(TimeoutError):
        generate_chat_reply(
            payload=payload,
            app_settings=settings,
            audit_repository=repo,
            llm_caller=fake_timeout_caller,
        )

    assert len(repo.records) == 1
    assert repo.records[0].status == "timeout"
    assert repo.records[0].error_code == "TimeoutError"


def test_noop_repository_accepts_record() -> None:
    repo = NoOpAuditRepository()
    repo.record(
        AuditRecord(
            input_hash="a" * 64,
            media_type="both",
            source="mock",
            model="test-model",
            status="ok",
            latency_ms=1,
        )
    )


def test_postgres_repository_swallows_connection_errors(monkeypatch) -> None:
    import psycopg

    def boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(psycopg, "connect", boom)
    repo = PostgresAuditRepository("postgresql://invalid")
    repo.record(
        AuditRecord(
            input_hash="b" * 64,
            media_type="manga",
            source="mock",
            model="test-model",
            status="ok",
            latency_ms=5,
        )
    )