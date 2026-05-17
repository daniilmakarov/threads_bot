# AGENTS.md — Threads AI Trend Analysis Project Guide

This file is the engineering operating guide for contributors and AI agents working in this repository.

## 1) Project Goal
Build a **local-first, low-cost AI agent platform** that:
- Scrapes Threads accounts/posts.
- Stores data in SQLite.
- Analyzes trends, topics, sentiment, and viral patterns.
- Sends summaries/reports to Telegram.
- Remains MVP-simple but extensible for multi-agent orchestration.

Core priorities:
1. Maintainability
2. Modularity
3. Resilience to Threads HTML changes
4. Beginner-friendly implementation

---

## 2) Preferred MVP Architecture
```text
threads-ai-agent/
├── app/
│   ├── scraper/threads_scraper.py
│   ├── ai/analyzer.py
│   ├── bot/telegram_bot.py
│   ├── database/db.py
│   └── main.py
├── data/posts.db
├── requirements.txt
├── .env
└── AGENTS.md
```

Architecture principles:
- **Separation of concerns:** scraper, AI, bot, DB stay isolated.
- **Single responsibility modules:** avoid giant files/classes.
- **Composition over inheritance.**
- **Async when useful:** I/O-heavy workflows should avoid blocking.
- **Observability first:** log every important boundary.
- **Fail-safe behavior:** retries, fallbacks, timeouts, and graceful errors.

---

## 3) Agent Responsibilities

### A) Scraper Agent
Responsibilities:
- Scrape Threads pages with Playwright.
- Implement retry/backoff.
- Maintain selector fallback chain.
- Handle anti-crash and parser edge cases.
- Improve stealth safely (headers, pacing, realistic waits).

Required output contract (minimum):
- `source_account`
- `post_id` (or deterministic fallback id)
- `content`
- `url`
- `posted_at` (nullable)
- `scraped_at`
- `engagement` (likes/replies/reposts when available)
- `scrape_status` (`success`/`partial`/`failed`)
- `error_reason` (nullable)

### B) AI Agent
Responsibilities:
- Summarization
- Trend detection
- Topic/theme extraction
- Sentiment analysis
- Viral pattern signal extraction

Required output contract (minimum):
- `summary`
- `top_trends[]`
- `topics[]`
- `sentiment_overview`
- `viral_signals[]`
- `confidence_notes`

### C) Telegram Agent
Responsibilities:
- Command handlers:
  - `/trends`
  - `/analyze`
  - `/account <username>`
  - `/summary`
- Notification/report formatting.
- Safe user-facing error handling.

Behavior requirements:
- Do not crash on upstream failures.
- Return concise outputs with timestamps and scope.
- Provide fallback message when analysis is unavailable.

---

## 4) Coding Rules
- Python **3.12**.
- Type hints for public interfaces and key internals.
- Docstrings for modules/classes/non-trivial functions.
- Keep files focused and functions small.
- Use clear naming and predictable data flow.
- Avoid overengineering; ship an MVP first.
- Never hardcode secrets.
- Use environment variables for all credentials/config.

Non-goals for MVP:
- Complex distributed orchestration
- Premature microservices
- Heavy abstractions without clear need

---

## 5) Scraping Rules (Threads)
- Use **Playwright** with **headless Chromium**.
- Assume DOM/selectors will change often.
- Use selector fallback lists and defensive parsing.
- Add capped exponential backoff for transient failures.
- Use explicit timeouts and navigation guards.
- Parse with BeautifulSoup4 when useful after page capture.
- Preserve enough metadata to debug scrape failures quickly.

Reliability checklist:
- Retry on transient/network/timeouts.
- Categorize errors (navigation, selector, parse, unknown).
- Log each scrape phase: `navigate -> wait -> extract -> parse -> persist`.

---

## 6) AI Analysis Rules (Ollama)
- Use local **Ollama** inference.
- Default model: `llama3`.
- Keep provider interface extensible for future `qwen3` support.

Prompting rules:
- Ground analysis strictly in provided posts.
- Prefer deterministic, structured output.
- No fabricated metrics.
- Keep summaries concise and actionable.

Failure handling:
- If Ollama is unavailable, return structured fallback with error context.
- Do not block Telegram command execution indefinitely.

---

## 7) Data & Configuration Rules
- Start with SQLite (`data/posts.db`).
- Keep schema simple and migration-friendly.
- Separate raw scraped data from derived analysis where practical.
- Keep secrets in `.env`.
- Update `.env.example` when adding config variables.

Recommended env vars:
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL` (default: `llama3`)
- `LOG_LEVEL`
- Scraper retry/timing settings

---

## 8) Logging, Error Handling, and Quality Bar
- Log at every external boundary (web scrape, DB I/O, model call, bot send).
- Use consistent severity and timestamped messages.
- Never swallow exceptions silently.
- Return structured errors across modules/agents.

Definition of done for each feature:
- Modular and documented.
- Includes logging and error handling.
- Uses env-based config.
- Preserves existing contracts.
- Understandable by new contributors.

---

## 9) MVP Build Order
1. `requirements.txt`
2. SQLite setup (`app/database/db.py`)
3. Threads scraper (`app/scraper/threads_scraper.py`)
4. Ollama analyzer (`app/ai/analyzer.py`)
5. Telegram bot (`app/bot/telegram_bot.py`)
6. Logging setup
7. Environment config
8. End-to-end error handling

---

## 10) Multi-Agent Workflow Guidelines
- Use explicit typed payloads between agents.
- Track `job_id` and timestamps end-to-end.
- Keep agent boundaries strict to reduce coupling.
- Isolate failures so one agent failure does not crash the full pipeline.
- Design interfaces so queue workers (Redis/Celery) can be added later.

---

## 11) Future Roadmap
After MVP stability:
- Embeddings
- Vector DB (ChromaDB)
- Redis queues
- Celery workers
- Dashboard/monitoring UI
- Stronger multi-agent orchestration
- Additional model backends

Guiding rule: **introduce complexity only when justified by real operational needs**.
