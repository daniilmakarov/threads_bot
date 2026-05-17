"""SQLite database utilities for storing scraped posts and analysis output."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class Database:
    """Simple SQLite data access layer for MVP use."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        """Create a SQLite connection."""

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create required tables if they do not already exist."""

        schema = """
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_account TEXT NOT NULL,
            post_id TEXT NOT NULL,
            content TEXT NOT NULL,
            post_url TEXT,
            posted_at TEXT,
            scraped_at TEXT NOT NULL,
            likes INTEGER,
            replies INTEGER,
            reposts INTEGER,
            UNIQUE(source_account, post_id)
        );

        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            summary TEXT NOT NULL,
            trends_json TEXT NOT NULL,
            topics_json TEXT NOT NULL,
            sentiment_overview TEXT NOT NULL,
            viral_signals_json TEXT NOT NULL
        );
        """

        with self._connect() as conn:
            conn.executescript(schema)
        logger.info("Database initialized at %s", self.db_path)

    def insert_post(self, post: dict[str, Any]) -> None:
        """Insert a scraped post into the database."""

        query = """
            INSERT OR IGNORE INTO posts (
                source_account, post_id, content, post_url, posted_at,
                scraped_at, likes, replies, reposts
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        with self._connect() as conn:
            conn.execute(
                query,
                (
                    post.get("source_account"),
                    post.get("post_id"),
                    post.get("content"),
                    post.get("url"),
                    post.get("posted_at"),
                    post.get("scraped_at"),
                    post.get("likes"),
                    post.get("replies"),
                    post.get("reposts"),
                ),
            )
        logger.debug("Inserted post for account=%s", post.get("source_account"))

    def fetch_recent_posts(self, limit: int = 20) -> list[dict[str, Any]]:
        """Fetch recent posts for analysis."""

        query = "SELECT * FROM posts ORDER BY id DESC LIMIT ?"
        with self._connect() as conn:
            rows = conn.execute(query, (limit,)).fetchall()
        return [dict(row) for row in rows]
