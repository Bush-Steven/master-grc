from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SentinelGRC API"
    app_env: str = "development"
    database_url: str
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"

    supabase_url: str
    supabase_publishable_key: str
    supabase_secret_key: str
    evidence_storage_bucket: str = "sentinelgrc-evidence"
    evidence_max_file_size: int = 10485760

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
