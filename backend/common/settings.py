"""Central configuration. All secrets/URIs come from environment or a .env file — never hardcoded."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo layout anchors so modules never guess relative paths.
BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
UNIVERSE_PATH = DATA_DIR / "universe.json"


class Settings(BaseSettings):
    """Typed view over the environment. Reads backend/.env then repo-root .env if present."""

    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM — Groq (OpenAI-compatible) serving open-source models
    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    groq_base_url: str = Field(default="https://api.groq.com", alias="GROQ_BASE_URL")
    gen_model: str = Field(default="llama-3.1-8b-instant", alias="TM_GEN_MODEL")
    extract_model: str = Field(default="llama-3.3-70b-versatile", alias="TM_EXTRACT_MODEL")
    judge_model: str = Field(default="llama-3.3-70b-versatile", alias="TM_JUDGE_MODEL")

    # Neo4j
    neo4j_uri: str = Field(default="bolt://localhost:7687", alias="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", alias="NEO4J_USER")
    neo4j_password: str = Field(default="temporalmind", alias="NEO4J_PASSWORD")

    # Postgres + pgvector
    database_url: str = Field(
        default="postgresql://temporalmind:temporalmind@localhost:5433/temporalmind",
        alias="DATABASE_URL",
    )

    # Langfuse (optional)
    langfuse_public_key: str | None = Field(default=None, alias="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str | None = Field(default=None, alias="LANGFUSE_SECRET_KEY")
    langfuse_host: str = Field(default="https://cloud.langfuse.com", alias="LANGFUSE_HOST")

    # Embeddings (local sentence-transformers)
    embed_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2", alias="TM_EMBED_MODEL"
    )
    embed_dim: int = Field(default=384, alias="TM_EMBED_DIM")

    @property
    def has_groq(self) -> bool:
        return bool(self.groq_api_key)

    @property
    def has_langfuse(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)


@lru_cache
def get_settings() -> Settings:
    """Cached singleton so env is parsed once per process."""
    return Settings()
