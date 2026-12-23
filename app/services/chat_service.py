import hashlib
import time

from app.config import Settings
from app.repositories.audit_repository import AuditRecord, AuditRepository, NoOpAuditRepository
from app.schemas import ChatRequest, ChatResponse, MediaMetadata


def _compute_input_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _call_llm_provider(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
    raise NotImplementedError("Proveedor LLM real pendiente de conectar.")


def generate_chat_reply(
    payload: ChatRequest,
    app_settings: Settings,
    audit_repository: AuditRepository | None = None,
) -> ChatResponse:
    repo = audit_repository or NoOpAuditRepository()
    input_hash = _compute_input_hash(payload.message)
    start = time.perf_counter()

    source: str = "mock" if not app_settings.llm_api_key else "llm"
    status: str = "error"
    error_code: str | None = None
    error_message: str | None = None

    try:
        if not app_settings.llm_api_key:
            vibe = list(payload.desired_vibe)
            if payload.genre and payload.genre not in vibe:
                vibe.append(payload.genre)

            metadata = MediaMetadata(
                intent="recommend",
                liked_titles=payload.liked_titles,
                desired_vibe=vibe,
                recommendations=[],
                language="unknown",
                confidence=0.0,
                source="mock",
                input_hash=input_hash,
            )
            response = ChatResponse(
                reply=f"[mock] Solicitud recibida ({payload.media_type}): {payload.message}",
                model=app_settings.llm_model,
                metadata=metadata,
            )
        else:
            response = _call_llm_provider(payload=payload, app_settings=app_settings)

        status = "ok"
        return response
    except TimeoutError as exc:
        status = "timeout"
        error_code = "TIMEOUT"
        error_message = str(exc)
        raise
    except Exception as exc:
        status = "error"
        error_code = type(exc).__name__
        error_message = str(exc)
        raise
    finally:
        latency_ms = int((time.perf_counter() - start) * 1000)
        repo.record(
            AuditRecord(
                input_hash=input_hash,
                media_type=payload.media_type,
                source=source,  # type: ignore[arg-type]
                model=app_settings.llm_model,
                status=status,  # type: ignore[arg-type]
                latency_ms=latency_ms,
                error_code=error_code,
                error_message=error_message,
            )
        )