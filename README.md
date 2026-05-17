# Threads AI Agent (MVP)

A local-first, beginner-friendly AI-powered Threads trend analysis project.

## Stack
- Python 3.12
- Flask (planned API layer)
- Playwright + BeautifulSoup4 (scraping)
- SQLite (local storage)
- Ollama (`llama3`) for analysis
- python-telegram-bot for notifications/commands

## Project Structure
```text
app/
  ai/analyzer.py
  bot/telegram_bot.py
  database/db.py
  scraper/threads_scraper.py
  config.py
  logging_config.py
  main.py
data/
requirements.txt
.env.example
AGENTS.md
```

## Installation
1. Create Python 3.12 environment:
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Install Playwright browser:
   ```bash
   playwright install chromium
   ```
4. Copy env template:
   ```bash
   cp .env.example .env
   ```
5. Set required values in `.env`:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `OLLAMA_BASE_URL`
   - `OLLAMA_MODEL`

## Run Locally
Start Ollama and pull model (first time):
```bash
ollama pull llama3
```

Run the bot:
```bash
python -m app.main
```

## Telegram Commands (MVP)
- `/trends` – placeholder trends response
- `/analyze` – placeholder analyze response
- `/account <username>` – scrape + analyze one account
- `/summary` – placeholder summary response

## Notes
- Scraper includes retries, timeout handling, resilient selector fallback, and duplicate filtering.
- Analyzer uses structured JSON prompting with fallback parsing.
- Scraped posts are saved automatically into SQLite with duplicate-safe inserts.
