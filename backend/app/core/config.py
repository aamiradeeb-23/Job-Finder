"""Application settings loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for Gulf SRE Job Intelligence API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Gulf SRE Job Intelligence"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_debug: bool = False
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    # NoDecode: allow CSV env values (not only JSON arrays).
    cors_origins: Annotated[
        list[str],
        NoDecode,
    ] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Security / JWT
    jwt_secret_key: str = Field(default="change-me-to-a-long-random-string", min_length=16)
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    admin_email: str = "admin@example.com"
    admin_password: str = "change-me"

    # Database
    database_url: str = (
        "postgresql+asyncpg://gulf_sre:gulf_sre_secret@localhost:5432/gulf_sre_jobs"
    )
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_echo: bool = False

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # AI / LLM (wired in Module 6; declared early for env parity)
    llm_provider: Literal["openai", "ollama"] = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_embedding_model: str = "nomic-embed-text"

    match_weight_semantic: float = 0.40
    match_weight_skills: float = 0.35
    match_weight_title: float = 0.15
    match_weight_location: float = 0.10

    # Scrapers / scheduler (Module 5 / 7)
    scraper_user_agent: str = "GulfSREJobIntelligence/1.0"
    scraper_request_timeout_seconds: int = 30
    scraper_rate_limit_per_minute: int = 20
    scraper_max_pages: int = 2
    scraper_max_jobs_per_source: int = 50
    scraper_headless: bool = True
    scraper_bayt_enabled: bool = True
    scraper_naukrigulf_enabled: bool = True
    scraper_gulftalent_enabled: bool = True
    scraper_indeed_enabled: bool = True
    scraper_careers_enabled: bool = True
    scheduler_enabled: bool = True
    scheduler_cron_daily: str = "0 6 * * *"
    scheduler_timezone: str = "Asia/Dubai"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                return value
            return [item.strip() for item in raw.split(",") if item.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def match_weights(self) -> dict[str, float]:
        return {
            "semantic": self.match_weight_semantic,
            "skills": self.match_weight_skills,
            "title": self.match_weight_title,
            "location": self.match_weight_location,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


def clear_settings_cache() -> None:
    """Clear cached settings (tests / runtime reconfigure)."""
    get_settings.cache_clear()
