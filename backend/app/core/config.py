from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    nexora_env: str = "development"
    nexora_app_name: str = "NEXORA — Business Intelligence Platform"
    nexora_debug: bool = True
    nexora_api_v1_prefix: str = "/api/v1"
    nexora_cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Security
    nexora_secret_key: str = "dev-only-change-this-secret-key-to-a-64-char-random-string-in-prod"
    nexora_jwt_algorithm: str = "HS256"
    nexora_access_token_expire_minutes: int = 60
    nexora_refresh_token_expire_days: int = 7

    # Database
    database_url: str = "postgresql+asyncpg://nexora:nexora_dev_pass@localhost:5432/nexora"
    database_sync_url: str = "postgresql+psycopg://nexora:nexora_dev_pass@localhost:5432/nexora"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Socrata SODA API (Datos Abiertos Colombia)
    socrata_app_token: str = ""
    socrata_base_url: str = "https://www.datos.gov.co"
    socrata_timeout_seconds: float = 20.0

    # AI Provider Abstraction (Phase 7)
    ai_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    deepseek_api_key: str = ""
    openai_api_key: str = ""
    gemini_api_key: str = ""

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.nexora_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
