# anime-ai-assistant

An end-to-end AI engineering project that applies **enterprise AI patterns**—structured outputs, hybrid RAG, stateful agents, LLMOps, and access control—to the anime domain.

> Status: **In development** (currently setting up Phase 1).

## Project goals

Rather than building a basic LLM wrapper, this repository evolves iteratively to explore how production AI systems are designed, evaluated, and secured:

- Reliable data contracts using structured outputs and strict schema validation.
- Grounded retrieval with verifiable citations and explicit "I don't know" behavior.
- Agentic workflows with tool calling and human-in-the-loop approvals.
- Observability, tracing, cost tracking, and automated regression evaluations.
- Governance and access control (using **episode-based anti-spoiler filtering** as an analogy for enterprise RBAC).

## Planned architecture & stack

- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy
- **Frontend:** React
- **Database:** PostgreSQL (`pgvector` planned for Phase 2)
- **Infrastructure:** Docker / Docker Compose
- **Testing & Observability:** `pytest`, OpenTelemetry / Langfuse or Arize Phoenix (planned)

## Roadmap

- [ ] **Phase 1 — Structured API & Auditing**
  FastAPI microservice extracting structured metadata from anime reviews/synopses with strict Pydantic validation, timeouts, retries, PostgreSQL audit logging, and `pytest` tests.
- [ ] **Phase 2 — Hybrid RAG with Verifiable Citations**
  Document ingestion and hybrid search (semantic + lexical) over lore/episode summaries, returning exact citations and refusing to answer when evidence is missing.
- [ ] **Phase 3 — Agent & Human-in-the-Loop**
  Stateful agent capable of querying lore and external anime data (read-only) and proposing watchlist updates (write actions) that require explicit user approval in the UI.
- [ ] **Phase 4 — Evaluation & Observability (LLMOps)**
  Tracing (latency, tokens, cost), prompt versioning, and a golden dataset to measure regressions across prompt/model changes.
- [ ] **Phase 5 — Governance & Spoiler-Safe RBAC**
  Backend metadata filtering based on user episode progress to prevent information leakage (spoilers), basic PII/prompt-injection guardrails, and technical documentation (`ARCHITECTURE.md` / `MODEL_CARD.md`).

## Setup

*Coming soon once Phase 1 scaffolding (`docker-compose.yml`, API, and tests) is added.*

## License

MIT (or update according to your preference).
