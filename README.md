# anime-ai-assistant

An end-to-end AI engineering project that applies enterprise AI patterns—structured outputs, hybrid RAG, stateful agents, LLMOps, and access control—to the anime and manga domain.

**Status:** Phases 1–5 completed as a local, single-user project. See `ARCHITECTURE.md` and `MODEL_CARD.md`.

## Features

- Questions about synopses and lore (ES/EN) with citations, or an explicit "I don't know".
- Recommendations based on your favourites, dislikes, medium and mood, with reasons.
- A web page at `/` for both.
- Runs locally and free with Ollama, or with any OpenAI-compatible provider.

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Web page |
| `POST /ask` | Question answering with citations |
| `POST /recommend` | Taste-based recommendations (no LLM needed) |
| `POST /chat` | Phase 1 structured chat, with audit logging |
| `/watchlist` | Watchlist: the model proposes, the user confirms (single user) |
| `GET /external/search` | Read-only AniList lookup; nothing is stored |
| `GET /health` | Health check |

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
- **Phase 3 — Recommendation Engine by Medium & Taste (Completed):** `POST /recommend` with `liked_titles`, `disliked_titles`, `media_type` and `desired_vibe`; excludes known titles and the wrong medium, and explains each result.
- **Phase 4 — Agents & Human-in-the-Loop Tools:** Read-only external catalog queries and watchlist/tracking change proposals requiring explicit user confirmation. (Completed)
- **Phase 5 — Evaluation, Guardrails & Spoiler Control:** Regression suite (ES/EN, medium accuracy, groundedness), latency/cost guardrails, and episode/chapter anti-spoiler filtering (plus `ARCHITECTURE.md` / `MODEL_CARD.md`).

## How it works

**Question answering:** catalog entries are split into chunks with stable IDs.
A lexical search and a `pgvector` semantic search are merged with Reciprocal Rank
Fusion. Results below `MIN_SIMILARITY` are discarded; with no evidence the LLM is
not called. Citations not present in the evidence are dropped.

**Recommendations:** works sharing genres (rarer genres weigh more) and hand-written
traits from `data/tags.json` score higher. Dark titles rank lower unless you like
or ask for them.

## Project layout

```text
app/ingestion    chunking and embedding ingestion
app/retrieval    lexical, semantic and hybrid search
app/services     chat, answers and recommendations
app/static       web page
data             catalog and tags
db/migrations    PostgreSQL schema
eval, scripts    evaluation questions and tools
tests            offline test suite
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Then open `http://127.0.0.1:8000`. Without `LLM_API_KEY` the app runs offline:
lexical search, returning the retrieved text instead of a written answer.

### Local models and semantic search

Requires [Ollama](https://ollama.com) and Docker.

```bash
ollama pull bge-m3
ollama pull llama3.2
docker compose up -d
```

Set in `.env`, then run `python -m app.ingestion.ingest`:

```text
LLM_API_KEY=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
EMBEDDING_MODEL=bge-m3
LLM_TIMEOUT_SECONDS=120
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/anime_ai
MIN_SIMILARITY=0.54
```

Migrations run automatically only when the database volume is first created; apply
later ones with `psql` (for example `005_watchlist.sql`). Run the ingestion again after editing the catalog or
changing the embedding model. The database password is for local development only.

## Adding a title

Add it to `data/media_catalog_extra.json` with your own summary, add its traits to
`data/tags.json`, and run the ingestion again.

## Spoiler control

`data/spoilers.json` holds facts beyond each premise, tagged with an anime episode.
They are hidden unless `/ask` receives `progress`, e.g. `{"Haikyu!!": 25}`, and are
filtered before retrieval. The LLM's own training knowledge is not controlled.

## Testing and evaluation

```bash
python -m pytest -v
python -m scripts.evaluate --semantic        # add --en for English questions
python -m scripts.calibrate                  # choose MIN_SIMILARITY
```

Spanish questions, 29 titles, `bge-m3`, threshold 0.54: expected chunk in the top 3
for 15/16, ranked first for 14/16, correct abstention 4/4. The set is small and was
written alongside the catalog, so treat these numbers as optimistic. They measure
retrieval, not the quality of the generated answers.

## Known limitations

- Catalog text is in Spanish; English is detected with a simple word heuristic.
- `/ask` and `/recommend` have no audit logging.
- No authentication; the rate limit is per process and the watchlist is shared:
  not ready for public deployment.
