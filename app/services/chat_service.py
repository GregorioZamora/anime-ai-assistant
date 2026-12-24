from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from collections.abc import Callable
from time import perf_counter
from typing import Any

from app.config import Settings
from app.repositories.audit_repository import AuditRecord, AuditRepository
from app.schemas import ChatRequest, ChatResponse, MediaMetadata, MediaRecommendation
from app.services.catalog_agent import run_catalog_reader

LlmCaller = Callable[[ChatRequest, Settings, str], dict[str, Any]]


def _compute_input_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _normalize_media_type(value: Any, fallback: str) -> str:
    if value in ("anime", "manga"):
        return value
    if fallback in ("anime", "manga"):
        return fallback
    return "anime"


def _build_metadata_from_llm(
    raw_meta: dict[str, Any],
    payload: ChatRequest,
    input_hash: str,
) -> MediaMetadata:
    raw_recs = raw_meta.get("recommendations") or []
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
            for t in (item.get("matched_themes") or [])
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
        confidence=float(raw_meta.get("confidence", 0.7)),
        source="llm",
        input_hash=input_hash,
    )


def _default_openai_caller(
    payload: ChatRequest,
    app_settings: Settings,
    input_hash: str,
) -> dict[str, Any]:
    body = {
        "model": app_settings.llm_model,
        "temperature": 0.3,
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

    req = urllib.request.Request(
        url="https://api.openai.com/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {app_settings.llm_api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    timeout_s = getattr(app_settings, "llm_timeout_seconds", 20)
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except TimeoutError as exc:
        raise TimeoutError("Timeout llamando al proveedor LLM") from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise TimeoutError("Timeout de red llamando al proveedor LLM") from exc
        raise RuntimeError(f"Error de red con el proveedor LLM: {exc.reason}") from exc

    content = data["choices"][0]["message"]["content"]
    return json.loads(content)


def _call_llm_provider(
    payload: ChatRequest,
    app_settings: Settings,
    input_hash: str,
    llm_caller: LlmCaller = _default_openai_caller,
) -> ChatResponse:
    raw = llm_caller(payload, app_settings, input_hash)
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