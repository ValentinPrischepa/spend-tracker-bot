from decimal import Decimal

from bot.parser import parse_expense


class TestParseExpense:
    def test_simple(self):
        assert parse_expense("coffee 4.50") == ("coffee", Decimal("4.50"))

    def test_integer_amount(self):
        assert parse_expense("taxi 15") == ("taxi", Decimal("15"))

    def test_multi_word_label(self):
        assert parse_expense("lunch with team 32.00") == (
            "lunch with team",
            Decimal("32.00"),
        )

    def test_extra_whitespace(self):
        assert parse_expense("  groceries   82.30  ") == (
            "groceries",
            Decimal("82.30"),
        )

    def test_no_amount(self):
        assert parse_expense("coffee") is None

    def test_empty_string(self):
        assert parse_expense("") is None

    def test_negative_amount(self):
        assert parse_expense("coffee -3.50") is None

    def test_zero_amount(self):
        assert parse_expense("coffee 0") is None

    def test_non_numeric_last_token(self):
        assert parse_expense("hello world") is None

    def test_only_number(self):
        assert parse_expense("4.50") is None

    def test_label_preserved(self):
        label, _ = parse_expense("Über Eats delivery 19.99")
        assert label == "Über Eats delivery"
