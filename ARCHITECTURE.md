# Architecture

A FastAPI application with a static web page, PostgreSQL (`pgvector`) and an
OpenAI-compatible model provider (Ollama by default for local use).

```text
/ask        -> spoiler and medium filter -> lexical + semantic -> RRF
               -> evidence? -> LLM with numbered citations | abstention
/recommend  -> catalog genres + hand-written traits (no LLM)
/watchlist  -> proposal (model or rules) -> user confirmation -> change
/external   -> AniList, read-only, not stored
/chat       -> Phase 1 structured chat with audit log (does not use retrieval)
```

## Decisions

- **Hybrid retrieval:** words catch exact names, embeddings catch meaning. Ranks are
  fused because the two scores are not comparable.
- **Filter before retrieval:** hidden spoilers never reach the model through context.
- **The model cannot mutate state:** it only creates proposals that expire.
- **Offline first:** everything degrades to lexical search or rules, and tests need
  no network.
- **Provider by configuration:** base URL and model names come from `.env`.

## Limits

Per-client rate limit (in memory, single process), provider timeout and
`LLM_MAX_TOKENS`. There is no authentication and the watchlist is shared.
