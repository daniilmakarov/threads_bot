"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(slots=True)
class Settings:
    """Project settings container."""

    app_env: str
    log_level: str
    sqlite_db_path: str
    scraper_max_retries: int
    scraper_timeout_ms: int
    scraper_headless: bool
    ollama_base_url: str
    ollama_model: str
    telegram_bot_token: str
    telegram_chat_id: str


def _bool_from_env(value: str, default: bool = True) -> bool:
    """Parse a boolean environment variable value."""

    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_settings() -> Settings:
    """Load application settings from environment variables."""

    load_dotenv()
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        sqlite_db_path=os.getenv("SQLITE_DB_PATH", "data/posts.db"),
        scraper_max_retries=int(os.getenv("SCRAPER_MAX_RETRIES", "3")),
        scraper_timeout_ms=int(os.getenv("SCRAPER_TIMEOUT_MS", "30000")),
        scraper_headless=_bool_from_env(os.getenv("SCRAPER_HEADLESS", "true"), default=True),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3"),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
    )
