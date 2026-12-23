from dataclasses import dataclass
import logging
from typing import Literal, Protocol

logger = logging.getLogger(__name__)

AuditStatus = Literal["ok", "error", "timeout"]
AuditSource = Literal["mock", "llm", "catalog"]


@dataclass(frozen=True)
class AuditRecord:
    input_hash: str
    media_type: str
    source: AuditSource
    model: str
    status: AuditStatus
    latency_ms: int
    tool_used: str | None = None
    error_code: str | None = None
    error_message: str | None = None


class AuditRepository(Protocol):
    def record(self, entry: AuditRecord) -> None: ...


class NoOpAuditRepository:
    def record(self, entry: AuditRecord) -> None:
        return None


class PostgresAuditRepository:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def record(self, entry: AuditRecord) -> None:
        safe_error = (entry.error_message or "")[:255] or None
        sql = """
            INSERT INTO chat_audit_logs (
                input_hash,
                media_type,
                source,
                model,
                status,
                latency_ms,
                tool_used,
                error_code,
                error_message
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            entry.input_hash,
            entry.media_type,
            entry.source,
            entry.model,
            entry.status,
            max(0, entry.latency_ms),
            entry.tool_used,
            entry.error_code,
            safe_error,
        )
        try:
            import psycopg

            with psycopg.connect(self._database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, params)
                conn.commit()
        except Exception as exc:
            logger.warning("No se pudo guardar el registro de auditoría en PostgreSQL: %s", exc)