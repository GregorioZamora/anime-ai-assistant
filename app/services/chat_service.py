from app.config import Settings
from app.schemas import ChatRequest, ChatResponse


def _build_mock_reply(payload: ChatRequest) -> str:
    genre_text = f" (género: {payload.genre})" if payload.genre else ""
    return (
        f"[mock] Recibido: '{payload.message}'{genre_text}. "
        f"Prepararé hasta {payload.max_recommendations} recomendaciones."
    )


def _call_llm_provider(payload: ChatRequest, app_settings: Settings) -> str:
    # Aquí irá la llamada real al SDK (OpenAI, etc.) usando:
    # - app_settings.llm_provider
    # - app_settings.llm_model
    # - app_settings.llm_api_key
    # - app_settings.prompt_version
    raise NotImplementedError(
        f"Proveedor '{app_settings.llm_provider}' aún no conectado."
    )


def generate_chat_reply(payload: ChatRequest, app_settings: Settings) -> ChatResponse:
    api_key = app_settings.llm_api_key.strip()

    if not api_key:
        reply_text = _build_mock_reply(payload)
    else:
        reply_text = _call_llm_provider(payload, app_settings)

    return ChatResponse(
        reply=reply_text,
        model=app_settings.llm_model,
    )