CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id  TEXT PRIMARY KEY,
    media_id  TEXT NOT NULL,
    title     TEXT NOT NULL,
    section   TEXT NOT NULL,
    language  TEXT NOT NULL,
    text      TEXT NOT NULL,
    embedding VECTOR(1536) NOT NULL
);
