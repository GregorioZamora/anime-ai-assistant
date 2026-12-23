import hashlib

from app.config import Settings
from app.schemas import ChatRequest, ChatResponse, MediaMetadata


def _compute_input_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _call_llm_provider(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
    raise NotImplementedError("Proveedor LLM real pendiente de conectar.")


def generate_chat_reply(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
    input_hash = _compute_input_hash(payload.message)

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
        return ChatResponse(
            reply=f"[mock] Solicitud recibida ({payload.media_type}): {payload.message}",
            model=app_settings.llm_model,
            metadata=metadata,
        )

    return _call_llm_provider(payload=payload, app_settings=app_settings)