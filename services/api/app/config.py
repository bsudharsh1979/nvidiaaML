"""Application configuration.

Everything has a sensible zero-config default so the whole platform runs offline with
no API keys and no external services (SQLite + deterministic tutor + local embeddings).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# services/api/app/config.py -> repo root is three parents up from app/.
API_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = API_ROOT.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "Adversarial Twin Academy"
    environment: str = "local"

    # --- Storage -----------------------------------------------------------------
    # SQLite default keeps the demo dependency-free. Point at Postgres+pgvector for prod.
    database_url: str = f"sqlite:///{API_ROOT / 'academy.db'}"

    # --- Course materials --------------------------------------------------------
    course_materials_dir: str = str(REPO_ROOT / "course-materials")
    content_dir: str = str(API_ROOT / "content")

    # --- Tutor / intelligence providers (all optional) ---------------------------
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"

    nim_base_url: str | None = None
    nvidia_api_key: str | None = None
    nvidia_nim_model: str = "meta/llama-3.1-8b-instruct"

    # Default tutor engine: "offline" | "openai" | "nim"
    tutor_engine: str = "offline"

    # --- Voice providers (all optional) ------------------------------------------
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str | None = None
    sarvam_api_key: str | None = None

    # --- Research provider (optional) --------------------------------------------
    perplexity_api_key: str | None = None

    # --- Observability (optional) ------------------------------------------------
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_host: str | None = None

    # --- Embeddings --------------------------------------------------------------
    # "local" deterministic hashing embeddings (default, offline) or "openai".
    embedding_provider: str = "local"
    embedding_dim: int = 384

    # --- CORS --------------------------------------------------------------------
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    # Modal web URLs are https://<workspace>--<app>-<fn>.modal.run (and custom domains).
    cors_origin_regex: str = r"https://.*\.modal\.run"

    # --- Cost governance ---------------------------------------------------------
    monthly_token_budget: int = 2_000_000

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
