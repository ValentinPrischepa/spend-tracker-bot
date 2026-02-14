from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING

import re

from bot.auth import authorized
from bot.db import Database, Expense
from bot.parser import parse_expense

if TYPE_CHECKING:
    from telegram import Update
    from telegram.ext import ContextTypes

_MD_ESCAPE_RE = re.compile(r"([_*`\[\]])")


def _esc(text: str) -> str:
    """Escape Markdown V1 special characters."""
    return _MD_ESCAPE_RE.sub(r"\\\1", text)


def _fmt(exp: Expense) -> str:
    return f"`{exp.id}` {_esc(exp.label)} — {exp.amount:.2f} {exp.currency}"


def _fmt_date(exp: Expense) -> str:
    ts = exp.created_at.strftime("%d %b %H:%M")
    return f"`{exp.id}` {ts}  {_esc(exp.label)} — {exp.amount:.2f} {exp.currency}"


def register(
    app,
    db: Database,
    allowed_user_ids: frozenset[int],
    default_currency: str,
) -> None:
    """Register all handlers on the Telegram application."""
    from telegram.ext import CommandHandler, MessageHandler, filters

    auth = authorized(allowed_user_ids)

    @auth
    async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Welcome to Spend Tracker!\n\n"
            "Send a message like `coffee 4.50` to record an expense.\n"
            "Type /help to see all commands.",
            parse_mode="Markdown",
        )

    @auth
    async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "*Message format:* `<label> <amount>`\n"
            "Example: `coffee 4.50`\n\n"
            "*Commands:*\n"
            "/today — today's spending\n"
            "/month — this month's spending by label\n"
            "/last N — last N entries (default 10)\n"
            "/delete ID — delete entry by ID\n"
            "/export — export this month as CSV",
            parse_mode="Markdown",
        )

    @auth
    async def today_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        expenses = db.get_today(user_id)
        if not expenses:
            await update.message.reply_text("No spending recorded today.")
            return
        total = sum(e.amount for e in expenses)
        lines = [_fmt_date(e) for e in expenses]
        lines.append(f"\n*Total: {total:.2f} {expenses[0].currency}*")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    @auth
    async def month_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        expenses = db.get_month(user_id)
        if not expenses:
            await update.message.reply_text("No spending recorded this month.")
            return
        grouped: dict[str, list[Expense]] = {}
        for e in expenses:
            grouped.setdefault(e.label, []).append(e)
        lines = []
        grand_total = sum(e.amount for e in expenses)
        for label, items in sorted(grouped.items()):
            subtotal = sum(e.amount for e in items)
            lines.append(f"*{_esc(label)}*: {subtotal:.2f} ({len(items)}x)")
        lines.append(f"\n*Total: {grand_total:.2f} {expenses[0].currency}*")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    @auth
    async def last_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        n = 10
        if context.args:
            try:
                n = max(1, min(int(context.args[0]), 100))
            except (ValueError, IndexError):
                pass
        expenses = db.get_last(user_id, n)
        if not expenses:
            await update.message.reply_text("No entries found.")
            return
        lines = [_fmt_date(e) for e in expenses]
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    @auth
    async def delete_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if not context.args:
            await update.message.reply_text("Usage: /delete <id>")
            return
        try:
            expense_id = int(context.args[0])
        except ValueError:
            await update.message.reply_text("Usage: /delete <id>")
            return
        if db.delete_expense(expense_id, user_id):
            await update.message.reply_text(f"Deleted entry `{expense_id}`.", parse_mode="Markdown")
        else:
            await update.message.reply_text("Entry not found or already deleted.")

    @auth
    async def export_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        expenses = db.get_month(user_id)
        if not expenses:
            await update.message.reply_text("No spending recorded this month.")
            return
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["id", "label", "amount", "currency", "created_at"])
        for e in expenses:
            writer.writerow([e.id, e.label, f"{e.amount:.2f}", e.currency, e.created_at.isoformat()])
        buf.seek(0)
        bio = io.BytesIO(buf.getvalue().encode())
        bio.name = "expenses.csv"
        await update.message.reply_document(document=bio)

    @auth
    async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        result = parse_expense(update.message.text)
        if result is None:
            await update.message.reply_text(
                "❌ Could not parse your message. Send like this: coffee 4.50"
            )
            return
        label, amount = result
        user_id = update.effective_user.id
        exp = db.add_expense(user_id, label, amount, default_currency)
        await update.message.reply_text(
            f"✅ Recorded: {_esc(exp.label)} — {exp.amount:.2f} {exp.currency}"
        )

    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("today", today_cmd))
    app.add_handler(CommandHandler("month", month_cmd))
    app.add_handler(CommandHandler("last", last_cmd))
    app.add_handler(CommandHandler("delete", delete_cmd))
    app.add_handler(CommandHandler("export", export_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
