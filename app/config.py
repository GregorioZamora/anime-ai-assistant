from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 15.0
    database_url: str | None = None
    llm_max_retries: int = 2
    llm_retry_backoff_seconds: float = 0.5


settings = Settings()