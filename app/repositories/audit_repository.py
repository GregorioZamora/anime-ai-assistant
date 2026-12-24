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
    tool_used: str | None = None


class AuditRepository(Protocol):
    def record(self, entry: AuditRecord) -> None: ...


class NoOpAuditRepository:
    def record(self, entry: AuditRecord) -> None:
        return None


class PostgresAuditRepository:
    def __init__(self, database_url: str, *, include_tool_column: bool = False) -> None:
        self.database_url = database_url
        self.include_tool_column = include_tool_column
        self.recent_tool_events: list[tuple[str, str | None]] = []

    def record(self, audit_record: AuditRecord) -> None:
        if audit_record.tool_used:
            self.recent_tool_events.append((audit_record.input_hash, audit_record.tool_used))
            logger.info(
                "audit_tool_used input_hash=%s tool_used=%s status=%s",
                audit_record.input_hash,
                audit_record.tool_used,
                audit_record.status,
            )

        try:
            with psycopg.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    if self.include_tool_column:
                        cur.execute(
                            """
                            INSERT INTO chat_audit_logs (
                                input_hash, media_type, source, status, latency_ms, tool_used
                            )
                            VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (
                                audit_record.input_hash,
                                audit_record.media_type,
                                audit_record.source,
                                audit_record.status,
                                audit_record.latency_ms,
                                audit_record.tool_used,
                            ),
                        )
                    else:
                        cur.execute(
                            """
                            INSERT INTO chat_audit_logs (
                                input_hash, media_type, source, status, latency_ms
                            )
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (
                                audit_record.input_hash,
                                audit_record.media_type,
                                audit_record.source,
                                audit_record.status,
                                audit_record.latency_ms,
                            ),
                        )
        except Exception:
            logger.exception("Failed to write audit record to PostgreSQL")