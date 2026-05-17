"""Telegram bot for scraping Threads accounts and returning AI summaries."""

from __future__ import annotations

import logging
from dataclasses import asdict

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from app.ai.analyzer import OllamaAnalyzer
from app.config import Settings
from app.database.db import Database
from app.scraper.threads_scraper import ThreadsScraper

logger = logging.getLogger(__name__)


class TrendsTelegramBot:
    """Telegram bot wrapper with trend analysis commands."""

    def __init__(self, settings: Settings, database: Database, analyzer: OllamaAnalyzer) -> None:
        self.settings = settings
        self.database = database
        self.analyzer = analyzer

    async def cmd_trends(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /trends command using recent stored posts."""

        try:
            posts = self.database.fetch_recent_posts(limit=30)
            if not posts:
                await update.message.reply_text("No posts found yet. Use /account <username> first.")
                return

            analysis = self.analyzer.analyze_posts(posts)
            trends = analysis.get("top_trends", [])
            if not trends:
                await update.message.reply_text("No strong trends detected yet.")
                return

            trend_lines = "\n".join([f"• {item}" for item in trends[:7]])
            await update.message.reply_text(f"Top Trends:\n{trend_lines}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("/trends failed: %s", exc)
            await update.message.reply_text("Could not generate trends right now. Please try again shortly.")

    async def cmd_summary(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /summary command using recent stored posts."""

        try:
            posts = self.database.fetch_recent_posts(limit=30)
            if not posts:
                await update.message.reply_text("No posts found yet. Use /account <username> first.")
                return

            analysis = self.analyzer.analyze_posts(posts)
            summary = analysis.get("summary", "No summary available.")
            sentiment = analysis.get("sentiment_overview", "unknown")
            topics = analysis.get("topics", [])
            topic_text = ", ".join(topics[:5]) if topics else "No recurring topics detected"

            await update.message.reply_text(
                f"Summary:\n{summary}\n\nSentiment: {sentiment}\nTopics: {topic_text}"
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("/summary failed: %s", exc)
            await update.message.reply_text("Could not generate summary right now. Please try again shortly.")

    async def cmd_account(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /account <username> by scraping then analyzing posts."""

        if not context.args:
            await update.message.reply_text("Usage: /account <username>")
            return

        username = context.args[0].strip().lstrip("@")
        if not username:
            await update.message.reply_text("Please provide a valid username: /account <username>")
            return

        await update.message.reply_text(f"Scraping @{username}... this may take a moment.")

        try:
            scraper = ThreadsScraper(
                headless=self.settings.scraper_headless,
                timeout_ms=self.settings.scraper_timeout_ms,
                max_retries=self.settings.scraper_max_retries,
                database=self.database,
            )
            result = await scraper.scrape_account(username)

            if result.status != "success" or not result.posts:
                reason = result.error_reason or "No posts could be scraped"
                await update.message.reply_text(f"Scrape failed for @{username}: {reason}")
                return

            analysis = self.analyzer.analyze_posts([asdict(post) for post in result.posts])
            summary = analysis.get("summary", "No summary available")
            trends = analysis.get("top_trends", [])
            trend_text = "\n".join([f"• {item}" for item in trends[:5]]) or "No strong trends found"

            await update.message.reply_text(
                f"Account @{username}\n"
                f"Posts scraped: {len(result.posts)}\n\n"
                f"Summary:\n{summary}\n\n"
                f"Top Trends:\n{trend_text}"
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("/account failed for @%s: %s", username, exc)
            await update.message.reply_text(
                f"Could not complete analysis for @{username} right now. Please try again shortly."
            )

    def build_app(self) -> Application:
        """Build Telegram application with registered handlers."""

        if not self.settings.telegram_bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")

        app = Application.builder().token(self.settings.telegram_bot_token).build()
        app.add_handler(CommandHandler("trends", self.cmd_trends))
        app.add_handler(CommandHandler("summary", self.cmd_summary))
        app.add_handler(CommandHandler("account", self.cmd_account))
        logger.info("Telegram bot handlers registered")
        return app
