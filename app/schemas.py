from typing import Literal
from pydantic import BaseModel, Field

MediaType = Literal["anime", "manga", "both"]
IntentType = Literal["recommend", "lore_qa", "mixed", "unknown"]
LanguageType = Literal["es", "en", "mixed", "unknown"]
SourceType = Literal["mock", "llm"]


class MediaRecommendation(BaseModel):
    title: str = Field(min_length=1)
    media_type: Literal["anime", "manga"]
    reason: str = Field(min_length=1)
    matched_themes: list[str] = Field(default_factory=list, max_length=5)


class MediaMetadata(BaseModel):
    intent: IntentType = "unknown"
    liked_titles: list[str] = Field(default_factory=list, max_length=10)
    desired_vibe: list[str] = Field(default_factory=list, max_length=8)
    recommendations: list[MediaRecommendation] = Field(default_factory=list, max_length=5)
    language: LanguageType = "unknown"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    source: SourceType = "llm"
    input_hash: str | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    media_type: MediaType = "both"
    liked_titles: list[str] = Field(default_factory=list, max_length=10)
    desired_vibe: list[str] = Field(default_factory=list, max_length=8)
    # Compatibilidad con el contrato anterior de los tests
    genre: str | None = None
    max_recommendations: int = Field(default=3, ge=1, le=5)


class ChatResponse(BaseModel):
    reply: str
    model: str
    metadata: MediaMetadata | None = None

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    # Obra -> último episodio visto, p. ej. {"Hunter x Hunter": 40}
    progress: dict[str, int] = Field(default_factory=dict)


class AskResponse(BaseModel):
    reply: str
    citations: list[str] = Field(default_factory=list)
    mode: Literal["mock", "llm"]


class RecommendRequest(BaseModel):
    liked_titles: list[str] = Field(min_length=1, max_length=10)
    media_type: MediaType = "both"
    max_recommendations: int = Field(default=3, ge=1, le=5)
    disliked_titles: list[str] = Field(default_factory=list, max_length=10)
    desired_vibe: list[str] = Field(default_factory=list, max_length=8)


class RecommendResponse(BaseModel):
    recommendations: list[MediaRecommendation]
    unknown_titles: list[str] = Field(default_factory=list)
