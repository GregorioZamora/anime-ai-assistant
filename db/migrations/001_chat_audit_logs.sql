CREATE TABLE IF NOT EXISTS chat_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    input_hash CHAR(64) NOT NULL,
    media_type VARCHAR(16) NOT NULL CHECK (media_type IN ('anime', 'manga', 'both')),
    source VARCHAR(16) NOT NULL CHECK (source IN ('mock', 'llm', 'catalog')),
    model VARCHAR(100) NOT NULL,
    status VARCHAR(16) NOT NULL CHECK (status IN ('ok', 'error', 'timeout')),
    latency_ms INTEGER NOT NULL CHECK (latency_ms >= 0),
    tool_used VARCHAR(64),
    error_code VARCHAR(64),
    error_message VARCHAR(255)
);

CREATE INDEX IF NOT EXISTS idx_chat_audit_logs_created_at
    ON chat_audit_logs (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_chat_audit_logs_input_hash
    ON chat_audit_logs (input_hash);

CREATE INDEX IF NOT EXISTS idx_chat_audit_logs_status_media
    ON chat_audit_logs (status, media_type);