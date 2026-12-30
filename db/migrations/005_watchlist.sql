CREATE TABLE IF NOT EXISTS watchlist (
    media_id TEXT PRIMARY KEY,
    added_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Cada cambio empieza como propuesta. La tabla sirve además de historial
CREATE TABLE IF NOT EXISTS watchlist_proposals (
    id         TEXT PRIMARY KEY,
    action     TEXT NOT NULL CHECK (action IN ('add', 'remove')),
    media_id   TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'pending'
               CHECK (status IN ('pending', 'confirmed', 'cancelled')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
