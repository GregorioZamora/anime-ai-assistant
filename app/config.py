from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    llm_model: str = "gpt-4o-mini"
    llm_provider: str = "openai"
    llm_api_key: str = ""
    prompt_version: str = "v1"
    database_url: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )


settings = Settings()