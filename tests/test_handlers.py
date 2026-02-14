from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from bot.handlers import register

ALLOWED = frozenset({111})


def _make_app_and_handlers(db):
    """Register handlers and return a dict mapping trigger -> handler func."""
    app = MagicMock()
    registered = []
    app.add_handler = lambda h: registered.append(h)
    register(app, db, ALLOWED, "EUR")
    return registered


def _make_update(user_id: int, text: str, *, is_command: bool = False):
    update = MagicMock()
    update.effective_user = MagicMock()
    update.effective_user.id = user_id
    update.message = MagicMock()
    update.message.text = text
    update.message.reply_text = AsyncMock()
    update.message.reply_document = AsyncMock()
    return update


def _make_context(*args):
    ctx = MagicMock()
    ctx.args = list(args)
    return ctx


def _find_handler(handlers, name: str | None = None, *, text: bool = False):
    """Find a registered handler by command name or text filter."""
    from telegram.ext import CommandHandler, MessageHandler

    for h in handlers:
        if text and isinstance(h, MessageHandler):
            return h.callback
        if isinstance(h, CommandHandler) and name in h.commands:
            return h.callback
    raise ValueError(f"Handler not found: {name}")


@pytest.mark.asyncio
class TestTextHandler:
    async def test_valid_expense(self, tmp_db):
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, text=True)
        update = _make_update(111, "coffee 4.50")
        await handler(update, _make_context())
        update.message.reply_text.assert_called_once()
        msg = update.message.reply_text.call_args[0][0]
        assert "✅" in msg
        assert "coffee" in msg
        assert "4.50" in msg

    async def test_parse_error(self, tmp_db):
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, text=True)
        update = _make_update(111, "nope")
        await handler(update, _make_context())
        msg = update.message.reply_text.call_args[0][0]
        assert "❌" in msg

    async def test_unauthorized_ignored(self, tmp_db):
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, text=True)
        update = _make_update(999, "coffee 4.50")
        await handler(update, _make_context())
        update.message.reply_text.assert_not_called()


@pytest.mark.asyncio
class TestCommands:
    async def test_start(self, tmp_db):
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "start")
        update = _make_update(111, "/start")
        await handler(update, _make_context())
        update.message.reply_text.assert_called_once()
        assert "Welcome" in update.message.reply_text.call_args[0][0]

    async def test_today_empty(self, tmp_db):
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "today")
        update = _make_update(111, "/today")
        await handler(update, _make_context())
        assert "No spending" in update.message.reply_text.call_args[0][0]

    async def test_today_with_entries(self, tmp_db):
        tmp_db.add_expense(111, "coffee", Decimal("4.50"), "EUR")
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "today")
        update = _make_update(111, "/today")
        await handler(update, _make_context())
        msg = update.message.reply_text.call_args[0][0]
        assert "coffee" in msg
        assert "Total" in msg

    async def test_delete(self, tmp_db):
        exp = tmp_db.add_expense(111, "coffee", Decimal("4.50"), "EUR")
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "delete")
        update = _make_update(111, f"/delete {exp.id}")
        await handler(update, _make_context(str(exp.id)))
        assert "Deleted" in update.message.reply_text.call_args[0][0]

    async def test_delete_not_found(self, tmp_db):
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "delete")
        update = _make_update(111, "/delete 999")
        await handler(update, _make_context("999"))
        assert "not found" in update.message.reply_text.call_args[0][0]

    async def test_last(self, tmp_db):
        tmp_db.add_expense(111, "a", Decimal("1"), "EUR")
        tmp_db.add_expense(111, "b", Decimal("2"), "EUR")
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "last")
        update = _make_update(111, "/last 1")
        await handler(update, _make_context("1"))
        msg = update.message.reply_text.call_args[0][0]
        assert "b" in msg
        # Only 1 entry returned (last 1)
        assert "a" not in msg

    async def test_export(self, tmp_db):
        tmp_db.add_expense(111, "coffee", Decimal("4.50"), "EUR")
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "export")
        update = _make_update(111, "/export")
        await handler(update, _make_context())
        update.message.reply_document.assert_called_once()

    async def test_month(self, tmp_db):
        tmp_db.add_expense(111, "coffee", Decimal("4.50"), "EUR")
        tmp_db.add_expense(111, "coffee", Decimal("3.00"), "EUR")
        handlers = _make_app_and_handlers(tmp_db)
        handler = _find_handler(handlers, "month")
        update = _make_update(111, "/month")
        await handler(update, _make_context())
        msg = update.message.reply_text.call_args[0][0]
        assert "coffee" in msg
        assert "7.50" in msg
