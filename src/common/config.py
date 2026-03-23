"""Application configuration loaded from environment / .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings."""

    # LLM provider: "ollama" or "openai"
    llm_provider: str = field(
        default_factory=lambda: os.getenv("LLM_PROVIDER", "ollama")
    )

    # Ollama
    ollama_base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    )
    ollama_model: str = field(
        default_factory=lambda: os.getenv("OLLAMA_MODEL", "llama3.1")
    )

    # OpenAI
    openai_api_key: str = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY", "")
    )
    openai_model: str = field(
        default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o")
    )

    @property
    def llm_base_url(self) -> str | None:
        """Base URL for the LLM API (None lets the client use its default)."""
        if self.llm_provider == "ollama":
            return self.ollama_base_url
        return None

    @property
    def llm_api_key(self) -> str:
        """API key — Ollama doesn't need one, so we use a placeholder."""
        if self.llm_provider == "ollama":
            return "ollama"  # Ollama ignores this but the client requires it
        return self.openai_api_key

    @property
    def llm_model(self) -> str:
        """Active model name based on the chosen provider."""
        if self.llm_provider == "ollama":
            return self.ollama_model
        return self.openai_model

    # Geocoding
    geocoding_user_agent: str = field(
        default_factory=lambda: os.getenv(
            "GEOCODING_USER_AGENT", "agentic-query-decomposition-ir"
        )
    )

    # Paths
    project_root: Path = _PROJECT_ROOT
    data_dir: Path = field(default_factory=lambda: _PROJECT_ROOT / "data")
    cache_dir: Path = field(default_factory=lambda: _PROJECT_ROOT / "data" / "cache")


def get_settings() -> Settings:
    """Return a fresh Settings instance (re-reads env vars)."""
    return Settings()
