# Model card

## Intended use

Personal and learning project: questions about a small anime and manga catalog and
taste-based suggestions. Not ready for public deployment.

## Models

| Task | Tested model |
| --- | --- |
| Embeddings | `bge-m3` (Ollama) |
| Answers and intent | `llama3.2` (Ollama) |

Other OpenAI-compatible providers are configurable but untested.

## Data

29 works with summaries in Spanish written for this project, hand-assigned traits
and a few spoiler notes with approximate episode numbers. None of it has been
independently verified.

## Evaluation

Measured on the author's machine before the spoiler filter was added:

- Retrieval (Spanish): 15/16 in top 3, 14/16 first, 4/4 abstentions.
- Retrieval (English, 17-title catalog): 4/5, abstentions 2/2.
- End-to-end regression: 9/9; latency median 13 s, max 39 s.

The sets are very small, so these results are optimistic.

## Limitations and risks

- A valid citation does not prove the sentence is supported by it.
- The model may use training knowledge, including spoilers.
- English detection is a word heuristic.
- Recommendations reflect subjective traits and a small catalog.
- With a remote provider, questions leave your machine.
