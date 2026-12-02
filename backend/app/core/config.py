from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = Path(__file__).resolve().parents[3]
ROOT_ENV_FILE = ROOT_DIR / ".env"
DEFAULT_SQLITE_URL = f"sqlite:///{(BACKEND_DIR / 'banking_ai.db').as_posix()}"


def _is_placeholder(value: str | None) -> bool:
    if not value:
        return True
    lowered = value.strip().lower()
    return "change_me" in lowered or lowered in {"", "none", "null", "your_api_key"}


class Settings(BaseSettings):
    """Application settings loaded from project root .env with safe fallbacks."""

    database_url: str = DEFAULT_SQLITE_URL
    llm_provider: str = "groq"
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-20b"
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3-nothink:latest"
    llm_timeout: float = 45.0
    llm_max_retries: int = 2
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_ENV_FILE), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def effective_database_url(self) -> str:
        """Return configured DATABASE_URL, or SQLite fallback if placeholder is unconfigured."""
        if _is_placeholder(self.database_url):
            return DEFAULT_SQLITE_URL
        return self.database_url

    @property
    def database_backend(self) -> str:
        return "sqlite" if self.effective_database_url.startswith("sqlite") else "postgresql"

    @property
    def database_fallback_active(self) -> bool:
        return _is_placeholder(self.database_url)

    @property
    def groq_configured(self) -> bool:
        return not _is_placeholder(self.groq_api_key)

    @property
    def active_model(self) -> str:
        return self.groq_model if self.llm_provider.lower() == "groq" else self.ollama_model


settings = Settings()
