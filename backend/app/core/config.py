from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "WindConfig AI Copilot API"
    environment: str = "local"
    database_url: str = Field(
        default="postgresql+psycopg://windconfig:windconfig@localhost:5432/windconfig",
        validation_alias=AliasChoices("DATABASE_URL", "POSTGRES_URL"),
    )
    frontend_origin: str = "http://localhost:5173"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_seconds: float = 20.0
    gemini_max_output_tokens: int = 1500
    ai_rate_limit_per_minute: int = 15
    knowledge_dir: str | None = None

    # Auth
    jwt_secret: str = "windconfig-dev-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 8  # 8 hours
    google_client_id: str | None = None  # Optional; needed only for Google OAuth

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_postgres_scheme(cls, value: str) -> str:
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value[len("postgres://") :]
            if value.startswith("postgresql://"):
                return "postgresql+psycopg://" + value[len("postgresql://") :]
        return value


settings = Settings()
