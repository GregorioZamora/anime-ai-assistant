-- 002_add_tool_used.sql
-- Añade la columna tool_used a la tabla de auditoría de forma idempotente.

ALTER TABLE chat_audit_logs
    ADD COLUMN IF NOT EXISTS tool_used VARCHAR(128) NULL;

CREATE INDEX IF NOT EXISTS ix_chat_audit_logs_tool_used
    ON chat_audit_logs (tool_used)
    WHERE tool_used IS NOT NULL;