from decimal import Decimal

import pytest

from bot.db import Database, Expense


@pytest.fixture()
def db(tmp_path):
    database = Database(str(tmp_path / "test.db"))
    yield database
    database.close()


class TestAddExpense:
    def test_returns_expense(self, db):
        exp = db.add_expense(1, "coffee", Decimal("4.50"), "EUR")
        assert isinstance(exp, Expense)
        assert exp.label == "coffee"
        assert exp.amount == Decimal("4.50")
        assert exp.currency == "EUR"
        assert exp.user_id == 1
        assert exp.id is not None

    def test_on_write_called(self, tmp_path):
        calls = []
        database = Database(str(tmp_path / "cb.db"), on_write=lambda: calls.append(1))
        database.add_expense(1, "x", Decimal("1"), "EUR")
        assert len(calls) == 1
        database.close()


class TestDeleteExpense:
    def test_delete_existing(self, db):
        exp = db.add_expense(1, "coffee", Decimal("4.50"), "EUR")
        assert db.delete_expense(exp.id) is True

    def test_delete_nonexistent(self, db):
        assert db.delete_expense(999) is False

    def test_any_user_can_delete(self, db):
        exp = db.add_expense(1, "coffee", Decimal("4.50"), "EUR")
        assert db.delete_expense(exp.id) is True


class TestQueries:
    def test_get_today_shared(self, db):
        db.add_expense(1, "a", Decimal("1"), "EUR")
        db.add_expense(1, "b", Decimal("2"), "EUR")
        db.add_expense(2, "c", Decimal("3"), "EUR")
        assert len(db.get_today()) == 3

    def test_get_month(self, db):
        db.add_expense(1, "a", Decimal("1"), "EUR")
        db.add_expense(2, "b", Decimal("2"), "EUR")
        assert len(db.get_month()) == 2

    def test_get_last(self, db):
        for i in range(15):
            db.add_expense(1, f"item{i}", Decimal("1"), "EUR")
        assert len(db.get_last(5)) == 5
        assert len(db.get_last()) == 10

    def test_get_last_order(self, db):
        db.add_expense(1, "first", Decimal("1"), "EUR")
        db.add_expense(2, "second", Decimal("2"), "EUR")
        results = db.get_last(2)
        assert results[0].label == "second"
