# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A personal expense tracking Telegram bot. Users send messages like `coffee 4.50` and the bot parses and stores the record. Restricted to a whitelist of allowed Telegram user IDs (unauthorized users get no response).

The full specification is in `spec.md`.

## Build / Test / Run

```bash
# Install dependencies
.venv/bin/pip install -r requirements.txt

# Run all tests
.venv/bin/python -m pytest tests/ -v

# Run a single test file
.venv/bin/python -m pytest tests/test_parser.py -v

# Run locally (polling mode) — requires .env with BOT_TOKEN + ALLOWED_USER_IDS
.venv/bin/python -m bot.main

# Docker
docker build -t spend-tracker-bot .
docker run --env-file .env spend-tracker-bot
```

## Architecture

- **Stack**: Python 3.11+, `python-telegram-bot` 21.10, SQLite, optional GCS sync
- **Message parser** (`bot/parser.py`): Last token is the amount (positive number), everything before is the label
- **Data model** (`bot/db.py`): Single `expenses` table in SQLite with columns: id, user_id, label, amount, currency (default EUR), created_at
- **Index**: `(user_id, created_at)` for per-user time-range queries
- **Commands** (`bot/handlers.py`): `/start`, `/help`, `/today`, `/month`, `/last <N>`, `/delete <id>`, `/export` (CSV)
- **Auth** (`bot/auth.py`): `@authorized` decorator; silently ignore unauthorized users
- **GCS sync** (`bot/gcs_sync.py`): Optional SQLite persistence for Cloud Run (enabled by `GCS_BUCKET` env var)
- **Config** (`bot/config.py`): Frozen dataclass from env vars. Webhook vs polling controlled by `WEBHOOK_URL`

## Key Behaviors

- Success response: `✅ Recorded: {label} — {amount} {currency}` (amount formatted to 2 decimal places)
- Parse error: `❌ Could not parse your message. Send like this: coffee 4.50`
- Unauthorized: No response at all