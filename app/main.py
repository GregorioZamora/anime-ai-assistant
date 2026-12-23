from fastapi import FastAPI

from app.config import settings
from app.schemas import ChatRequest, ChatResponse
from app.services.chat_service import generate_chat_reply

app = FastAPI(title="Anime & Manga AI Assistant")


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    return generate_chat_reply(payload=payload, app_settings=settings)
