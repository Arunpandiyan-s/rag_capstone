"""
Application configuration.

All environment-specific and tunable values live here, sourced from
environment variables / a `.env` file via pydantic-settings. Nothing
in the rest of the codebase should read `os.environ` directly -- it
should depend on a `Settings` instance instead (see
`app.api.dependencies.get_settings`).
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Values are read from environment variables (case-insensitive) or
    from a `.env` file in the project root. See `.env.example` for the
    full list of supported variables and their defaults.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    # --- Application ---------------------------------------------------
    APP_NAME: str = "Agentic RAG Backend"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # --- API -----------------------------------------------------------
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # --- Google Gemini LLM ----------------------------------------------
    GOOGLE_API_KEY: str = Field(
        default=...,
        description="API key for Google Generative AI (Gemini). Required.",
    )
    LLM_MODEL: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    LLM_TEMPERATURE: float = 0.0
    LLM_TIMEOUT_SECONDS: int = 60

    # --- Tavily Web Search ----------------------------------------------
    TAVILY_API_KEY: str = Field(
        default="",
        description="API key for Tavily Web Search. Required for agentic web search fallback.",
    )

    # --- Embeddings -------------------------------------------------------
    EMBEDDING_MODEL: str = "mixedbread-ai/mxbai-embed-large-v1"
    # "cuda" in the original notebook; defaults to "cpu" here because most
    # backend deployment targets don't have a GPU. Override via env var.
    EMBEDDING_DEVICE: Literal["cpu", "cuda"] = "cpu"
    EMBEDDING_NORMALIZE: bool = True

    # --- Chunking ---------------------------------------------------------
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100

    # --- Vector store (ChromaDB) -------------------------------------------
    CHROMA_PATH_RAW: str = Field(default="./chroma_db", alias="CHROMA_PERSIST_DIRECTORY")
    COLLECTION_NAME: str = "agentic_rag"

    @property
    def CHROMA_PATH(self) -> str:  # noqa: N802
        return self.CHROMA_PATH_RAW

    # --- Retrieval ----------------------------------------------------------
    TOP_K: int = 3

    # --- Uploads --------------------------------------------------------------
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 50
    # Comma-separated in the environment (e.g. ".pdf,.docx"); parsed below.
    ALLOWED_UPLOAD_EXTENSIONS_RAW: str = Field(default=".pdf", alias="ALLOWED_UPLOAD_EXTENSIONS")

    # --- CORS -----------------------------------------------------------------
    # Comma-separated in the environment (e.g. "https://a.com,https://b.com").
    CORS_ALLOW_ORIGINS_RAW: str = Field(default="*", alias="CORS_ALLOW_ORIGINS")

    # --- PostgreSQL -----------------------------------------------------------
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "rag_db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "123456"
    DATABASE_URL_RAW: str = Field(default="", alias="DATABASE_URL")

    @property
    def DATABASE_URL(self) -> str:  # noqa: N802
        if self.DATABASE_URL_RAW.strip():
            return self.DATABASE_URL_RAW.strip()
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # --- JWT / Auth -----------------------------------------------------------
    SECRET_KEY: str = "change_this_secret_key_in_production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # --- Cost Configuration ---------------------------------------------------
    LLM_INPUT_COST_PER_1M: float = 0.15
    LLM_OUTPUT_COST_PER_1M: float = 0.60
    LLM_CURRENCY: str = "USD"

    @property
    def ALLOWED_UPLOAD_EXTENSIONS(self) -> tuple[str, ...]:  # noqa: N802
        return tuple(ext.strip() for ext in self.ALLOWED_UPLOAD_EXTENSIONS_RAW.split(","))

    @property
    def CORS_ALLOW_ORIGINS(self) -> tuple[str, ...]:  # noqa: N802
        return tuple(origin.strip() for origin in self.CORS_ALLOW_ORIGINS_RAW.split(","))

    def ensure_directories(self) -> None:
        """Create upload / vector-store directories if they don't exist."""
        Path(self.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
        Path(self.CHROMA_PATH).mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return a cached, process-wide `Settings` instance.

    Cached with `lru_cache` so `Settings()` (which reads and validates
    the environment) only runs once per process, while still being
    injectable/overridable in tests via FastAPI's dependency overrides.
    """
    return Settings()
