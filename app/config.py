from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    # Cualquier API compatible con la de OpenAI (OpenAI, Ollama...)
    llm_base_url: str = "https://api.openai.com/v1"
    embedding_model: str = "text-embedding-3-small"
    # Depende del modelo de embeddings: se calcula con scripts.calibrate
    min_similarity: float = 0.3
    # Límites de coste y abuso
    llm_max_tokens: int = 500
    rate_limit_per_minute: int = 20
    llm_timeout_seconds: float = 15.0
    database_url: str | None = None
    llm_max_retries: int = 2
    llm_retry_backoff_seconds: float = 0.5


settings = Settings()