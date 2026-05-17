"""Ollama AI analysis services for summaries, trends, sentiment, and recurring topics."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

import requests

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class AnalysisResult:
    """Structured analysis response for downstream services."""

    summary: str
    top_trends: list[str]
    topics: list[str]
    sentiment_overview: str
    viral_signals: list[str]
    confidence_notes: str

    def to_dict(self) -> dict[str, Any]:
        """Convert result dataclass to dictionary."""

        return {
            "summary": self.summary,
            "top_trends": self.top_trends,
            "topics": self.topics,
            "sentiment_overview": self.sentiment_overview,
            "viral_signals": self.viral_signals,
            "confidence_notes": self.confidence_notes,
        }


class OllamaClient:
    """Small HTTP client wrapper for Ollama generation API."""

    def __init__(self, base_url: str, timeout_seconds: int = 60) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate(self, model: str, prompt: str) -> str:
        """Call Ollama generate endpoint and return text response."""

        payload = {"model": model, "prompt": prompt, "stream": False}
        response = requests.post(
            f"{self.base_url}/api/generate",
            json=payload,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        return response.json().get("response", "")


class PromptBuilder:
    """Build deterministic prompts for trend analysis."""

    @staticmethod
    def build_trend_analysis_prompt(posts: list[dict[str, Any]]) -> str:
        """Construct prompt that requests strict JSON fields."""

        post_lines = []
        for post in posts[:30]:
            content = str(post.get("content", "")).strip()
            if content:
                post_lines.append(f"- {content}")

        posts_blob = "\n".join(post_lines)
        return (
            "You are analyzing Threads posts. Use only the provided text. "
            "Return ONLY valid JSON with keys: "
            "summary (string), top_trends (array of strings), topics (array of strings), "
            "sentiment_overview (string), viral_signals (array of strings), confidence_notes (string).\n"
            "Rules:\n"
            "- summary: concise 2-4 sentences\n"
            "- top_trends: 3-7 concrete trends\n"
            "- topics: recurring themes only\n"
            "- sentiment_overview: one of positive/neutral/negative/mixed\n"
            "- viral_signals: short bullets about repeat hooks/formats\n"
            "- confidence_notes: mention ambiguity if evidence is weak\n"
            f"Posts:\n{posts_blob}"
        )


class ResponseParser:
    """Parse and normalize AI responses into structured analysis."""

    @staticmethod
    def parse_analysis_output(output: str) -> AnalysisResult:
        """Parse LLM output with robust fallback behavior."""

        try:
            parsed = json.loads(output)
            return AnalysisResult(
                summary=str(parsed.get("summary", "")).strip() or "No summary produced.",
                top_trends=ResponseParser._normalize_list(parsed.get("top_trends")),
                topics=ResponseParser._normalize_list(parsed.get("topics")),
                sentiment_overview=ResponseParser._normalize_sentiment(parsed.get("sentiment_overview")),
                viral_signals=ResponseParser._normalize_list(parsed.get("viral_signals")),
                confidence_notes=str(parsed.get("confidence_notes", "")).strip() or "No confidence notes.",
            )
        except json.JSONDecodeError:
            logger.warning("Model output was not valid JSON; returning fallback result")
            return AnalysisResult(
                summary=output[:500] if output else "Analysis output was empty.",
                top_trends=[],
                topics=[],
                sentiment_overview="unknown",
                viral_signals=[],
                confidence_notes="Model returned non-JSON output.",
            )

    @staticmethod
    def _normalize_list(value: Any) -> list[str]:
        if not isinstance(value, list):
            return []
        normalized = [str(item).strip() for item in value if str(item).strip()]
        return normalized[:10]

    @staticmethod
    def _normalize_sentiment(value: Any) -> str:
        allowed = {"positive", "neutral", "negative", "mixed"}
        sentiment = str(value).strip().lower()
        return sentiment if sentiment in allowed else "unknown"


class OllamaAnalyzer:
    """High-level analysis service using Ollama-backed generation."""

    def __init__(self, base_url: str, model: str, timeout_seconds: int = 60) -> None:
        self.model = model
        self.client = OllamaClient(base_url=base_url, timeout_seconds=timeout_seconds)

    def analyze_posts(self, posts: list[dict[str, Any]]) -> dict[str, Any]:
        """Summarize posts, detect trends/topics, and classify sentiment."""

        if not posts:
            return AnalysisResult(
                summary="No posts available for analysis.",
                top_trends=[],
                topics=[],
                sentiment_overview="unknown",
                viral_signals=[],
                confidence_notes="No input data.",
            ).to_dict()

        prompt = PromptBuilder.build_trend_analysis_prompt(posts)

        try:
            raw_output = self.client.generate(model=self.model, prompt=prompt)
            result = ResponseParser.parse_analysis_output(raw_output)
            return result.to_dict()
        except requests.RequestException as exc:
            logger.error("Ollama request failed: %s", exc)
            return AnalysisResult(
                summary="Analysis unavailable due to Ollama connection error.",
                top_trends=[],
                topics=[],
                sentiment_overview="unknown",
                viral_signals=[],
                confidence_notes=str(exc),
            ).to_dict()
