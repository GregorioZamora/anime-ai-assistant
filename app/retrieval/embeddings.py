"""Embeddings: convierten textos en vectores y miden su parecido."""

import math
from collections.abc import Callable
from typing import Any

from app.config import Settings
from app.services.chat_service import _post_openai_json

EMBEDDING_MODEL = "text-embedding-3-small"

PostJson = Callable[[str, dict[str, str], dict[str, Any], float], dict[str, Any]]


def embed(text: str, settings: Settings, post_json: PostJson = _post_openai_json) -> list[float]:
    """Pide a OpenAI el vector de un texto."""
    if not settings.llm_api_key:
        raise RuntimeError("Falta LLM_API_KEY para calcular embeddings")

    data = post_json(
        "https://api.openai.com/v1/embeddings",
        {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        },
        {"model": EMBEDDING_MODEL, "input": text},
        settings.llm_timeout_seconds,
    )
    try:
        return data["data"][0]["embedding"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("Respuesta de embeddings con formato inesperado") from exc


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """1 = misma dirección, 0 = sin relación."""
    if len(a) != len(b):
        raise ValueError("Los vectores deben tener la misma longitud")
    dot = sum(x * y for x, y in zip(a, b))
    norms = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norms if norms else 0.0
