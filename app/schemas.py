from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    max_recommendations: int = Field(default=3, ge=1, le=10)
    genre: str | None = Field(default=None, max_length=40)


class ChatResponse(BaseModel):
    reply: str
    model: str