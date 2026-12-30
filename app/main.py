import http.client
import logging
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi import FastAPI, HTTPException, Query

from app.api_watchlist import router as watchlist_router
from app.tools.external_catalog import search_external
from app.config import settings
from app.repositories.audit_repository import (
    NoOpAuditRepository,
    PostgresAuditRepository,
)
from app.schemas import (
    AskRequest,
    AskResponse,
    ChatRequest,
    ChatResponse,
    RecommendRequest,
    RecommendResponse,
)
from app.services.answer_service import ask
from app.services.chat_service import generate_chat_reply
from app.services.recommend_service import recommend

logger = logging.getLogger(__name__)
app = FastAPI(title="Anime & Manga AI Assistant")
app.include_router(watchlist_router)

_audit_repository = (
    PostgresAuditRepository(settings.database_url)
    if settings.database_url
    else NoOpAuditRepository()
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    try:
        return generate_chat_reply(
            payload=payload,
            app_settings=settings,
            audit_repository=_audit_repository,
        )
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="El proveedor LLM ha superado el tiempo de espera.",
        ) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Error del proveedor LLM: {exc}",
        ) from exc


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(payload: AskRequest) -> AskResponse:
    try:
        return ask(payload.question, settings, payload.progress)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="El proveedor LLM ha superado el tiempo de espera.",
        ) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Error del proveedor LLM: {exc}",
        ) from exc


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/recommend", response_model=RecommendResponse)
def recommend_endpoint(payload: RecommendRequest) -> RecommendResponse:
    return recommend(payload)


@app.get("/external/search")
def external_search(
    title: str = Query(min_length=2, max_length=100),
) -> dict[str, object]:
    try:
        results = search_external(title)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        logger.warning("AniList no disponible: %s", exc)
        raise HTTPException(
            status_code=502, detail="AniList no está disponible ahora."
        ) from exc
    return {"source": "AniList", "results": results}
