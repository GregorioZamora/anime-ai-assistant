from fastapi import FastAPI
from app.config import settings
from app.schemas import *

app = FastAPI(title="anime-ai-assistant", version="0.1.0")

@app.get("/health")
def health_check():
    return{
        "status" : "ok",
        "environment":settings.app_env,
        "model": settings.llm_model
    }

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload:ChatRequest) -> ChatResponse:
    genre_text= f"(género: {payload.genre})" if payload.genre else ""
    reply_text= (f"Recibido: '{payload.message}'{genre_text}."
    f"Prepararé hasta {payload.max_recommendations} recomendaciones.")

    return ChatResponse(reply=reply_text, model=settings.llm_model,)

