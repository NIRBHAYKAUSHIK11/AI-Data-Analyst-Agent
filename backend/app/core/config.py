"""Application configuration via Pydantic Settings."""
from __future__ import annotations

from functools import lru_cache
from typing import List, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"
    secret_key: str = "dev-secret-change-me"
    access_token_ttl_min: int = 60
    algorithm: str = "HS256"

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    allowed_hosts: str = ""  # comma-separated; only enforced in production

    # Database
    database_url: str = "sqlite+aiosqlite:///./analyst.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    rate_limit_per_min: int = 60

    # LLM
    llm_provider: Literal["openai", "anthropic", "ollama", "google"] = "openai"
    llm_model: str = "gpt-4o"
    llm_fallback_model: str = "claude-3-5-sonnet-latest"
    openai_api_key: str = ""
    # Optional override for the OpenAI-compatible endpoint. Set to
    # https://openrouter.ai/api/v1 to route through OpenRouter; leave empty
    # to use the default api.openai.com.
    openai_api_base: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # SQL safety
    sql_statement_timeout_s: int = 30
    sql_max_rows: int = 10_000

    # Observability
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "ai-data-analyst-agent"
    otel_exporter_otlp_endpoint: str = ""

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        level = value.upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if level not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {sorted(allowed)}")
        return level

    @field_validator("access_token_ttl_min", "sql_statement_timeout_s", "sql_max_rows", "rate_limit_per_min")
    @classmethod
    def positive_int(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Value must be greater than 0")
        return value

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.app_env != "production":
            return self
        if self.secret_key == "dev-secret-change-me" or len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be set to a strong value in production")
        if "*" in self.cors_origins_list:
            raise ValueError("CORS_ORIGINS cannot include '*' in production")
        if not self.allowed_hosts_list:
            raise ValueError("ALLOWED_HOSTS must be configured in production")
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai in production")
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic in production")
        if self.llm_provider == "google" and not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is required when LLM_PROVIDER=google in production")
        return self

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_hosts_list(self) -> List[str]:
        return [h.strip() for h in self.allowed_hosts.split(",") if h.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
