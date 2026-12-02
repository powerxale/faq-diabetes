"""Configuration settings for the Diabetes AI Librarian service."""

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable fallbacks."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Base paths (resolved relative to backend directory)
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    ROOT_DIR: Path = Path(__file__).resolve().parent.parent.parent

    # Wiki content paths
    DOCS_DIR: Path = ROOT_DIR / "frontend" / "src" / "content" / "docs"
    CATALOG_PATH: Path = ROOT_DIR / "frontend" / "src" / "content" / "docs" / "catalog.md"

    # LLM Settings
    LIBRARIAN_MODEL: str = "gemini/gemini-2.5-flash"
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    LLM_TIMEOUT_SECONDS: float = 15.0

    # Operational & Security Settings
    RATE_LIMIT_PER_MINUTE: int = 30
    MAX_RATE_LIMIT_IPS: int = 10000
    CACHE_TTL_SECONDS: int = 3600
    MAX_CACHE_ENTRIES: int = 512
    MAX_REQUEST_BODY_BYTES: int = 8192
    ENABLE_API_DOCS: bool = False
    ALLOWED_HOSTS: List[str] = [
        "localhost",
        "127.0.0.1",
        "testserver",
    ]
    CORS_ORIGINS: List[str] = [
        "http://localhost:4321",
        "http://127.0.0.1:4321",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


settings = Settings()
