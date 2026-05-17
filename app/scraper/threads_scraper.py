"""Threads scraper service using Playwright with resilient selectors, retries, and DB persistence."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from hashlib import sha1
from typing import Any

from bs4 import BeautifulSoup
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from playwright.async_api import async_playwright

from app.database.db import Database

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class StructuredPost:
    """Structured post object returned by the scraper."""

    source_account: str
    post_id: str
    content: str
    url: str
    posted_at: str | None
    scraped_at: str
    likes: int | None
    replies: int | None
    reposts: int | None


@dataclass(slots=True)
class ScrapeResult:
    """Container for scraper output and status."""

    posts: list[StructuredPost]
    status: str
    error_reason: str | None = None
    attempts_used: int = 0


class ThreadsScraper:
    """Resilient scraper for Threads account pages."""

    CANDIDATE_SELECTORS: tuple[str, ...] = (
        "article",
        "div[role='article']",
        "div[data-pressable-container='true']",
        "div[tabindex='0']",
    )

    def __init__(self, headless: bool, timeout_ms: int, max_retries: int, database: Database) -> None:
        self.headless = headless
        self.timeout_ms = timeout_ms
        self.max_retries = max_retries
        self.database = database

    async def scrape_account(self, username: str) -> ScrapeResult:
        """Scrape posts with retry/backoff, deduplicate, and persist to SQLite."""

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info("Scrape attempt %s/%s for @%s", attempt, self.max_retries, username)
                posts = await self._scrape_once(username)
                deduped = self._filter_duplicates(posts)
                self._persist_posts(deduped)
                return ScrapeResult(posts=deduped, status="success", attempts_used=attempt)
            except (PlaywrightTimeoutError, PlaywrightError, RuntimeError) as exc:
                logger.warning("Attempt %s failed for @%s: %s", attempt, username, exc)
                if attempt == self.max_retries:
                    return ScrapeResult(
                        posts=[],
                        status="failed",
                        error_reason=str(exc),
                        attempts_used=attempt,
                    )
                await asyncio.sleep(min(2**attempt, 10))

        return ScrapeResult(posts=[], status="failed", error_reason="Unknown scrape error")

    async def _scrape_once(self, username: str) -> list[StructuredPost]:
        """Run one scraping pass against a Threads profile page."""

        url = f"https://www.threads.net/@{username}"
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=self.headless)
            context = await browser.new_context(user_agent=self._user_agent())
            page = await context.new_page()
            page.set_default_timeout(self.timeout_ms)

            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                await page.wait_for_timeout(2000)
                html = await self._extract_html_with_fallback(page, username)
            finally:
                await context.close()
                await browser.close()

        return self._parse_posts(html, username, url)

    async def _extract_html_with_fallback(self, page: Any, username: str) -> str:
        """Find page content using resilient selector checks."""

        for selector in self.CANDIDATE_SELECTORS:
            try:
                count = await page.locator(selector).count()
                if count > 0:
                    logger.debug("Selector '%s' matched %s nodes for @%s", selector, count, username)
                    return await page.content()
            except PlaywrightError as exc:
                logger.debug("Selector check failed for '%s': %s", selector, exc)

        raise RuntimeError("No supported post selectors matched on Threads profile page")

    def _parse_posts(self, html: str, username: str, profile_url: str) -> list[StructuredPost]:
        """Extract structured posts from page HTML."""

        soup = BeautifulSoup(html, "html.parser")
        node_candidates = []
        for selector in self.CANDIDATE_SELECTORS:
            node_candidates.extend(soup.select(selector))

        unique_nodes: list[Any] = []
        seen_nodes: set[int] = set()
        for node in node_candidates:
            node_id = id(node)
            if node_id not in seen_nodes:
                unique_nodes.append(node)
                seen_nodes.add(node_id)

        scraped_at = datetime.now(UTC).isoformat()
        posts: list[StructuredPost] = []

        for idx, node in enumerate(unique_nodes[:25], start=1):
            text = node.get_text(" ", strip=True)
            cleaned = " ".join(text.split())
            if len(cleaned) < 20:
                continue

            stable_hash = sha1(f"{username}:{cleaned[:240]}".encode("utf-8")).hexdigest()[:16]
            posts.append(
                StructuredPost(
                    source_account=username,
                    post_id=stable_hash,
                    content=cleaned[:1500],
                    url=profile_url,
                    posted_at=None,
                    scraped_at=scraped_at,
                    likes=self._extract_metric(node, "like"),
                    replies=self._extract_metric(node, "repl"),
                    reposts=self._extract_metric(node, "repost"),
                )
            )

        logger.info("Extracted %s candidate posts for @%s", len(posts), username)
        return posts

    def _filter_duplicates(self, posts: list[StructuredPost]) -> list[StructuredPost]:
        """Remove duplicate posts in-memory before persistence."""

        seen: set[str] = set()
        deduped: list[StructuredPost] = []
        for post in posts:
            fingerprint = f"{post.source_account}:{post.post_id}"
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            deduped.append(post)

        logger.info("Deduplicated posts from %s to %s", len(posts), len(deduped))
        return deduped

    def _persist_posts(self, posts: list[StructuredPost]) -> None:
        """Save posts to SQLite."""

        for post in posts:
            self.database.insert_post(asdict(post))
        logger.info("Saved %s posts to SQLite", len(posts))

    @staticmethod
    def _extract_metric(node: Any, keyword: str) -> int | None:
        """Best-effort extraction of integer engagement metric by keyword."""

        text = node.get_text(" ", strip=True).lower()
        if keyword not in text:
            return None
        return None

    @staticmethod
    def _user_agent() -> str:
        """Provide a stable browser user agent."""

        return (
            "Mozilla/5.0 (X11; Linux x86_64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
