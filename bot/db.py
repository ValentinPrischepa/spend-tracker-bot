from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Callable


@dataclass
class Expense:
    id: int
    user_id: int
    label: str
    amount: Decimal
    currency: str
    created_at: datetime


_SCHEMA = """\
CREATE TABLE IF NOT EXISTS expenses (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    label      TEXT    NOT NULL,
    amount     TEXT    NOT NULL,
    currency   TEXT    NOT NULL DEFAULT 'EUR',
    created_at TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS ix_expenses_user_date
    ON expenses (user_id, created_at);
"""


def _row_to_expense(row: tuple) -> Expense:
    return Expense(
        id=row[0],
        user_id=row[1],
        label=row[2],
        amount=Decimal(row[3]),
        currency=row[4],
        created_at=datetime.fromisoformat(row[5]),
    )


class Database:
    def __init__(
        self, path: str, *, on_write: Callable[[], None] | None = None
    ) -> None:
        self._conn = sqlite3.connect(path)
        self._conn.execute("PRAGMA journal_mode=DELETE")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA)
        self._on_write = on_write

    def _notify(self) -> None:
        if self._on_write is not None:
            self._on_write()

    def add_expense(
        self, user_id: int, label: str, amount: Decimal, currency: str
    ) -> Expense:
        cur = self._conn.execute(
            "INSERT INTO expenses (user_id, label, amount, currency) "
            "VALUES (?, ?, ?, ?) RETURNING *",
            (user_id, label, str(amount), currency),
        )
        row = cur.fetchone()
        self._conn.commit()
        self._notify()
        return _row_to_expense(row)

    def delete_expense(self, expense_id: int, user_id: int) -> bool:
        cur = self._conn.execute(
            "DELETE FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, user_id),
        )
        self._conn.commit()
        deleted = cur.rowcount > 0
        if deleted:
            self._notify()
        return deleted

    def get_today(self, user_id: int) -> list[Expense]:
        rows = self._conn.execute(
            "SELECT * FROM expenses "
            "WHERE user_id = ? AND date(created_at) = date('now') "
            "ORDER BY created_at",
            (user_id,),
        ).fetchall()
        return [_row_to_expense(r) for r in rows]

    def get_month(self, user_id: int, *, limit: int = 10_000) -> list[Expense]:
        rows = self._conn.execute(
            "SELECT * FROM expenses "
            "WHERE user_id = ? "
            "AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now') "
            "ORDER BY created_at LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [_row_to_expense(r) for r in rows]

    def get_last(self, user_id: int, n: int = 10) -> list[Expense]:
        rows = self._conn.execute(
            "SELECT * FROM expenses "
            "WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, n),
        ).fetchall()
        return [_row_to_expense(r) for r in rows]

    def close(self) -> None:
        self._conn.close()
