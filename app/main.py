"""Main entrypoint wiring config, DB, analyzer, and Telegram bot."""

from __future__ import annotations

import logging

from app.ai.analyzer import OllamaAnalyzer
from app.bot.telegram_bot import TrendsTelegramBot
from app.config import load_settings
from app.database.db import Database
from app.logging_config import setup_logging

logger = logging.getLogger(__name__)


def start_bot() -> None:
    """Start telegram bot polling loop."""

    settings = load_settings()
    database = Database(settings.sqlite_db_path)
    database.init_db()
    analyzer = OllamaAnalyzer(settings.ollama_base_url, settings.ollama_model)

    bot = TrendsTelegramBot(settings=settings, database=database, analyzer=analyzer)
    app = bot.build_app()
    logger.info("Starting Telegram bot polling")
    app.run_polling()


if __name__ == "__main__":
    settings = load_settings()
    setup_logging(settings.log_level)
    start_bot()
