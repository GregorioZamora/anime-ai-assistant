# anime-ai-assistant

An end-to-end AI engineering project that applies enterprise AI patterns—structured outputs, hybrid RAG, stateful agents, LLMOps, and access control—to the anime and manga domain.

**Status:** Phases 1 and 2 completed. Next: Phase 3 (recommendation engine).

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
- **Frontend:** single HTML page at `/` (React planned)
- **Database:** PostgreSQL with `pgvector`
- **Infrastructure:** Docker Compose (database); Ollama or any OpenAI-compatible provider
- **Testing & Observability:** `pytest` (offline-capable suite); OpenTelemetry / Langfuse or Arize Phoenix (planned)

## Roadmap

- **Phase 1 — Base HTTP, Schemas & Reliability (Completed):** `POST /chat` with `ChatRequest`/`ChatResponse` and `MediaMetadata` (`anime`/`manga`/`both`), uniform `[mock]` mode, SHA-256 `input_hash`, timeouts and exponential backoff retries (`llm_max_retries`, `llm_retry_backoff_seconds`), PostgreSQL audit logging (`PostgresAuditRepository` with `NoOpAuditRepository` fallback), explicit `504`/`502` HTTP error mapping, and offline `pytest` coverage.
- **Phase 2 — Hybrid Search & Lore with Citations (Completed):** Ingestion of synopses and lore (stored in Spanish; questions in ES/EN), hybrid retrieval (lexical + semantic), grounded answers with citations, and abstention when evidence is insufficient.
- **Phase 3 — Recommendation Engine by Medium & Taste:** History cross-referencing (`liked_titles`, `media_type`, `desired_vibe`), duplicate and wrong-medium penalties, and explainable ranking with reasons.
- **Phase 4 — Agents & Human-in-the-Loop Tools:** Read-only external catalog queries and watchlist/tracking change proposals requiring explicit user confirmation.
- **Phase 5 — Evaluation, Guardrails & Spoiler Control:** Regression suite (ES/EN, medium accuracy, groundedness), latency/cost guardrails, and episode/chapter anti-spoiler filtering (plus `ARCHITECTURE.md` / `MODEL_CARD.md`).

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
```

Without `LLM_API_KEY` the app runs offline with lexical search. For local models,
install [Ollama](https://ollama.com), then:

```bash
ollama pull bge-m3
ollama pull llama3.2
docker compose up -d
python -m app.ingestion.ingest
```

and set in `.env`:

```text
LLM_API_KEY=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
EMBEDDING_MODEL=bge-m3
LLM_TIMEOUT_SECONDS=120
MIN_SIMILARITY=0.54
```

Start the app with `uvicorn app.main:app --reload` and open `http://127.0.0.1:8000`.

## Testing and evaluation

```bash
python -m pytest -v
python -m scripts.evaluate --semantic        # add --en for English questions
python -m scripts.calibrate                  # choose MIN_SIMILARITY
```
