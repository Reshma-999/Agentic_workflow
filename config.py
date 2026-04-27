"""
backend/core/config.py
───────────────────────
Central settings loaded from environment variables.
"""

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── OpenAI ────────────────────────────────────────────────────────────────
    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")
    openai_model: str = Field("gpt-4o", alias="OPENAI_MODEL")
    openai_temperature: float = Field(0.1, alias="OPENAI_TEMPERATURE")
    max_tokens: int = Field(4096, alias="MAX_TOKENS")

    # ── GitHub ────────────────────────────────────────────────────────────────
    github_token: str = Field(..., alias="GITHUB_TOKEN")
    github_webhook_secret: str = Field("", alias="GITHUB_WEBHOOK_SECRET")
    github_app_id: str = Field("", alias="GITHUB_APP_ID")

    # ── Agent ─────────────────────────────────────────────────────────────────
    agent_max_iterations: int = Field(10, alias="AGENT_MAX_ITERATIONS")
    agent_verbose: bool = Field(True, alias="AGENT_VERBOSE")
    enable_chain_of_thought: bool = Field(True, alias="ENABLE_CHAIN_OF_THOUGHT")

    # ── API ───────────────────────────────────────────────────────────────────
    api_host: str = Field("0.0.0.0", alias="API_HOST")
    api_port: int = Field(8000, alias="API_PORT")
    cors_origins: list[str] = Field(["http://localhost:5173"], alias="CORS_ORIGINS")

    # ── GCP ───────────────────────────────────────────────────────────────────
    gcp_project_id: str = Field("", alias="GCP_PROJECT_ID")
    gcp_region: str = Field("us-central1", alias="GCP_REGION")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
