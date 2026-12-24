from __future__ import annotations

import hashlib
from time import perf_counter

from app.config import Settings
from app.repositories.audit_repository import AuditRecord, AuditRepository
from app.schemas import ChatRequest, ChatResponse, MediaMetadata, MediaRecommendation
from app.services.catalog_agent import run_catalog_reader


def _compute_input_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _call_llm_provider(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
    raise NotImplementedError(
        f"Proveedor LLM real pendiente de conectar ({app_settings.llm_model})."
    )


def generate_chat_reply(
    payload: ChatRequest,
    app_settings: Settings | None = None,
    audit_repository: AuditRepository | None = None,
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
            return _call_llm_provider(payload, settings)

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