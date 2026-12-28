# anime-ai-assistant

An end-to-end AI engineering project that applies enterprise AI patterns—structured outputs, hybrid RAG, stateful agents, LLMOps, and access control—to the anime and manga domain.

**Status:** Phase 1 completed; moving into Phase 2 (hybrid search & lore with citations).

## Project goals

Rather than building a basic LLM wrapper, this repository evolves iteratively to explore how production AI systems are designed, evaluated, and secured:

- Reliable data contracts using structured outputs and strict schema validation (`anime`, `manga`, and `both`), uniform `[mock]` fallback mode, and SHA-256 `input_hash` tracking.
- Grounded retrieval with verifiable citations and explicit abstention ("I don't know") when evidence is missing.
- Preference-aware recommendation ranking across media types and user history with explicit explanations.
- Agentic workflows with read-only external catalog tools and human-in-the-loop approvals for state changes.
- Observability, tracing, cost tracking, and automated regression evaluations.
- Governance and access control (using episode/chapter-based anti-spoiler filtering as an analogy for enterprise RBAC).

## Architecture & stack

- **Backend:** Python, FastAPI, Pydantic, psycopg
- **Frontend:** React (planned)
- **Database:** PostgreSQL (`pgvector` planned for Phase 2)
- **Infrastructure:** Docker / Docker Compose (planned)
- **Testing & Observability:** `pytest` (offline-capable suite); OpenTelemetry / Langfuse or Arize Phoenix (planned)

## Roadmap

- **Phase 1 — Base HTTP, Schemas & Reliability (Completed):** `POST /chat` with `ChatRequest`/`ChatResponse` and `MediaMetadata` (`anime`/`manga`/`both`), uniform `[mock]` mode, SHA-256 `input_hash`, timeouts and exponential backoff retries (`llm_max_retries`, `llm_retry_backoff_seconds`), PostgreSQL audit logging (`PostgresAuditRepository` with `NoOpAuditRepository` fallback), explicit `504`/`502` HTTP error mapping, and offline `pytest` coverage.
- **Phase 2 — Hybrid Search & Lore with Citations (Next):** Ingestion of synopses, entries, and lore (ES/EN), hybrid retrieval (lexical + semantic), grounded answers with citations, and abstention when evidence is insufficient.
- **Phase 3 — Recommendation Engine by Medium & Taste:** History cross-referencing (`liked_titles`, `media_type`, `desired_vibe`), duplicate and wrong-medium penalties, and explainable ranking with reasons.
- **Phase 4 — Agents & Human-in-the-Loop Tools:** Read-only external catalog queries and watchlist/tracking change proposals requiring explicit user confirmation.
- **Phase 5 — Evaluation, Guardrails & Spoiler Control:** Regression suite (ES/EN, medium accuracy, groundedness), latency/cost guardrails, and episode/chapter anti-spoiler filtering (plus `ARCHITECTURE.md` / `MODEL_CARD.md`).

## Setup

Install dependencies and configure the environment:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Optional audit logging (PostgreSQL 13+):

```bash
createdb anime_ai
psql -d anime_ai -f db/migrations/001_chat_audit_logs.sql
psql -d anime_ai -f db/migrations/002_add_tool_used.sql
```

Start the API:

```bash
uvicorn app.main:app --reload
```

Questions with citations (`POST /ask`, body `{"question": "..."}`) work offline with
lexical search. For semantic search and LLM answers, set `LLM_API_KEY`, start the
database with `docker compose up -d` and run `python -m app.ingestion.ingest`.

Run the offline test suite:

```bash
python -m pytest -v
```
