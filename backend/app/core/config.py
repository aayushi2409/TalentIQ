"""Application settings, read from environment variables / a local .env file.
Nothing sensitive is hardcoded."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TalentIQ API"
    app_version: str = "1.0.0"
    database_url: str = "postgresql+psycopg2://talentiq:talentiq@localhost:5432/talentiq"

    jwt_secret: str = "change-me-in-.env"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: int = 45

    upload_dir: str = "./storage/resumes"
    faiss_path: str = "./storage/faiss.index"
    max_upload_mb: int = 5
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
