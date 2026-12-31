from __future__ import annotations

import hashlib
import http.client
import json
import math
import urllib.error
import urllib.request
from collections.abc import Callable
from time import perf_counter
from typing import Any

from app.config import Settings
from app.repositories.audit_repository import AuditRecord, AuditRepository
from app.schemas import ChatRequest, ChatResponse, MediaMetadata, MediaRecommendation
from app.services.catalog_agent import run_catalog_reader
import time

RETRYABLE_HTTP_CODES = {408, 429, 500, 502, 503, 504}

LlmCaller = Callable[[ChatRequest, Settings, str], dict[str, Any]]


def _compute_input_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _normalize_media_type(value: Any, fallback: str) -> str:
    if value in ("anime", "manga"):
        return value
    if fallback in ("anime", "manga"):
        return fallback
    return "anime"


def _normalize_confidence(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return min(max(number, 0.0), 1.0)


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _build_metadata_from_llm(
    raw_meta: dict[str, Any],
    payload: ChatRequest,
    input_hash: str,
) -> MediaMetadata:
    raw_recs = _as_list(raw_meta.get("recommendations"))
    recommendations: list[MediaRecommendation] = []
    for item in raw_recs[: payload.max_recommendations]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        reason = str(item.get("reason") or "Recomendación generada por LLM").strip()
        if not title:
            continue
        themes = [
            str(t).strip()
            for t in _as_list(item.get("matched_themes"))
            if str(t).strip()
        ][:5]
        recommendations.append(
            MediaRecommendation(
                title=title,
                media_type=_normalize_media_type(
                    item.get("media_type"), payload.media_type
                ),
                reason=reason,
                matched_themes=themes,
            )
        )

    return MediaMetadata(
        intent=(
            raw_meta.get("intent")
            if raw_meta.get("intent") in ("recommend", "lore_qa", "mixed", "unknown")
            else "unknown"
        ),
        liked_titles=list(payload.liked_titles)[:10],
        desired_vibe=list(payload.desired_vibe)[:8],
        recommendations=recommendations,
        language=(
            raw_meta.get("language")
            if raw_meta.get("language") in ("es", "en", "mixed", "unknown")
            else "unknown"
        ),
        confidence=_normalize_confidence(raw_meta.get("confidence", 0.7)),
        source="llm",
        input_hash=input_hash,
    )


def _post_openai_json(
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
    timeout_s: float,
) -> dict[str, Any]:
    req = urllib.request.Request(
        url=url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _default_openai_caller(
    payload: ChatRequest,
    app_settings: Settings,
    input_hash: str,
    *,
    post_json: Callable[[str, dict[str, str], dict[str, Any], float], dict[str, Any]] = _post_openai_json,
) -> dict[str, Any]:
    body = {
        "model": app_settings.llm_model,
        "temperature": 0.3,
        "max_tokens": app_settings.llm_max_tokens,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "Responde SOLO con JSON válido con las claves: "
                    '{"reply": str, "metadata": {"intent": "recommend|lore_qa|mixed|unknown", '
                    '"language": "es|en|mixed|unknown", "confidence": float, '
                    '"recommendations": [{"title": str, "media_type": "anime|manga", '
                    '"reason": str, "matched_themes": [str]}]}}.'
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "message": payload.message,
                        "media_type": payload.media_type,
                        "liked_titles": payload.liked_titles,
                        "desired_vibe": payload.desired_vibe,
                        "max_recommendations": payload.max_recommendations,
                    },
                    ensure_ascii=False,
                ),
            },
        ],
    }

    headers = {
        "Authorization": f"Bearer {app_settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    url = f"{app_settings.llm_base_url.rstrip('/')}/chat/completions"
    timeout_s = float(getattr(app_settings, "llm_timeout_seconds", 20))
    max_retries = int(getattr(app_settings, "llm_max_retries", 2))
    backoff_base_s = float(getattr(app_settings, "llm_retry_backoff_seconds", 0.5))

    last_timeout: TimeoutError | None = None

    for attempt in range(max_retries + 1):
        try:
            data = post_json(url, headers, body, timeout_s)
            try:
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)
            except (KeyError, IndexError, TypeError) as exc:
                raise ValueError("Respuesta del proveedor LLM con formato inesperado") from exc
        except TimeoutError as exc:
            last_timeout = exc
            if attempt == max_retries:
                raise TimeoutError("Timeout llamando al proveedor LLM") from exc
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRYABLE_HTTP_CODES or attempt == max_retries:
                raise RuntimeError(
                    f"Error HTTP del proveedor LLM ({exc.code}): {exc.reason}"
                ) from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                last_timeout = TimeoutError("Timeout de red llamando al proveedor LLM")
                if attempt == max_retries:
                    raise last_timeout from exc
            elif attempt == max_retries:
                raise RuntimeError(
                    f"Error de red con el proveedor LLM: {exc.reason}"
                ) from exc

        except (OSError, http.client.HTTPException) as exc:
            # Conexión cortada a mitad de la respuesta
            if attempt == max_retries:
                raise RuntimeError(f"Error de red con el proveedor LLM: {exc}") from exc

        sleep_s = backoff_base_s * (2**attempt)
        time.sleep(sleep_s)

    raise last_timeout or RuntimeError("Error inesperado llamando al proveedor LLM")


def _call_llm_provider(
    payload: ChatRequest,
    app_settings: Settings,
    input_hash: str,
    llm_caller: LlmCaller = _default_openai_caller,
) -> ChatResponse:
    raw = llm_caller(payload, app_settings, input_hash)
    if not isinstance(raw, dict):
        raise ValueError("La respuesta del LLM no es un objeto JSON")
    reply = str(raw.get("reply") or "").strip()
    if not reply:
        raise ValueError("La respuesta del LLM no incluye 'reply' válido")

    raw_meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    metadata = _build_metadata_from_llm(raw_meta, payload, input_hash)
    return ChatResponse(
        reply=reply,
        model=app_settings.llm_model or "llm",
        metadata=metadata,
    )


def generate_chat_reply(
    payload: ChatRequest,
    app_settings: Settings | None = None,
    audit_repository: AuditRepository | None = None,
    llm_caller: LlmCaller | None = None,
) -> ChatResponse:
    settings = app_settings if app_settings is not None else Settings()
    input_hash = _compute_input_hash(payload.message)
    started_at = perf_counter()

    source = "mock"
    model = settings.llm_model or "mock"
    status = "error"
    tool_used: str | None = None
    error_code: str | None = None
    error_message: str | None = None

    try:
        if settings.llm_api_key:
            source = "llm"
            model = settings.llm_model or "llm"
            caller = llm_caller if llm_caller is not None else _default_openai_caller
            response = _call_llm_provider(
                payload, settings, input_hash, llm_caller=caller
            )
            status = "ok"
            return response

        limit = payload.max_recommendations or 3
        agent_result = run_catalog_reader(
            query=payload.message,
            media_type=payload.media_type,
            limit=limit,
        )
        tool_used = agent_result.tool_used

        titles = (
            ", ".join(item["title_es"] for item in agent_result.items)
            or "sin coincidencias en catálogo"
        )
        reply = f"[mock] ({payload.media_type} | {tool_used}) Recomendaciones: {titles}"

        recommendations = []
        for item in agent_result.items:
            raw_type = item.get("media_type")
            if raw_type in ("anime", "manga"):
                item_media_type = raw_type
            elif payload.media_type in ("anime", "manga"):
                item_media_type = payload.media_type
            else:
                item_media_type = "anime"

            recommendations.append(
                MediaRecommendation(
                    title=item["title_es"],
                    media_type=item_media_type,
                    reason=item.get("synopsis_es", "Coincidencia del catálogo local"),
                )
            )

        metadata = MediaMetadata(
            intent="unknown",
            liked_titles=list(payload.liked_titles),
            desired_vibe=list(payload.desired_vibe),
            recommendations=recommendations,
            language="unknown",
            confidence=0.0,
            source=source,
            input_hash=input_hash,
        )

        status = "ok"
        return ChatResponse(
            reply=reply,
            model=model,
            metadata=metadata,
        )
    except TimeoutError as exc:
        status = "timeout"
        error_code = type(exc).__name__
        error_message = str(exc)
        raise
    except Exception as exc:
        status = "error"
        error_code = type(exc).__name__
        error_message = str(exc)
        raise
    finally:
        if audit_repository is not None:
            latency_ms = int((perf_counter() - started_at) * 1000)
            audit_repository.record(
                AuditRecord(
                    input_hash=input_hash,
                    media_type=payload.media_type,
                    source=source,
                    model=model,
                    status=status,
                    latency_ms=latency_ms,
                    tool_used=tool_used,
                    error_code=error_code,
                    error_message=error_message,
                )
            )