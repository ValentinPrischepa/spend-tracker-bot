from __future__ import annotations

import functools
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from telegram import Update
    from telegram.ext import ContextTypes


def authorized(allowed_user_ids: frozenset[int]):
    """Decorator that silently ignores updates from non-whitelisted users."""

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(
            update: Update, context: ContextTypes.DEFAULT_TYPE
        ):
            user = update.effective_user
            if user is None or user.id not in allowed_user_ids:
                return
            return await func(update, context)

        return wrapper

    return decorator
