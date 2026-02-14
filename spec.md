# Spend Tracker Bot — Application Specification

## Overview

A personal spend tracking application powered by a Telegram bot. Users send a message with a spending label and amount, the bot parses it and stores the record (label, amount, timestamp) in a database. The bot is restricted to a whitelist of allowed Telegram user IDs.

---

## 1. User Interaction

### Message Format

The user sends a plain text message to the Telegram bot in one of these formats:

```
<label> <amount>
```

**Examples:**

```
coffee 4.50
groceries 82.30
taxi 15
lunch with team 32.00
```

**Parsing rules:**
- The **last token** in the message is always the amount (a positive number, integer or decimal).
- Everything before the amount is the **label** (trimmed of whitespace).
- If the message cannot be parsed (no valid number at the end, negative number, or empty label), the bot replies with a helpful error message and an example.

### Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message with usage instructions |
| `/help` | Show message format and available commands |
| `/today` | Show today's spending summary (total + list of entries) |
| `/month` | Show current month's spending summary grouped by label |
| `/last <N>` | Show last N entries (default 10) |
| `/delete <id>` | Delete a specific entry by its ID |
| `/export` | Export current month's data as a CSV file sent to the chat |

### Bot Responses

- **On successful entry:** `✅ Recorded: {label} — {amount} {currency}` (respond with the stored amount formatted to 2 decimal places)
- **On error:** `❌ Could not parse your message. Send like this: coffee 4.50`
- **On unauthorized access:** No response at all (silently ignore messages from non-whitelisted users, do not reveal the bot's existence)

---

## 2. Data Model

### `expenses` table

| Column | Type | Description                    |
|--------|------|--------------------------------|
| `id` | `SERIAL` / auto-increment | Primary key                    |
| `user_id` | `BIGINT` | Telegram user ID of the sender |
| `label` | `VARCHAR(255)` | Spending category/description  |
| `amount` | `DECIMAL(10,2)` | Spend amount                   |
| `currency` | `VARCHAR(3)` | Currency code, default `EUR`   |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Auto-set on insert (UTC)       |

### Index

- Index on `(user_id, created_at)` for efficient per-user time-range queries.