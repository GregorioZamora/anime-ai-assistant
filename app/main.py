from fastapi import FastAPI
from app.config import settings
from app.schemas import *
from app.services.chat_service import generate_chat_reply

app = FastAPI(title="anime-ai-assistant", version="0.1.0")

@app.get("/health")
def health_check():
    return{
        "status" : "ok",
        "environment":settings.app_env,
        "model": settings.llm_model
    }

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    return generate_chat_reply(payload=payload, app_settings=settings)
