from __future__ import annotations

from decimal import Decimal, InvalidOperation


def parse_expense(text: str) -> tuple[str, Decimal] | None:
    """Parse ``"label amount"`` from *text*.

    Returns ``(label, amount)`` on success or ``None`` when the message
    cannot be parsed (missing amount, negative/zero value, empty label).
    """
    if len(text) > 500:
        return None
    parts = text.strip().split()
    if len(parts) < 2:
        return None
    try:
        amount = Decimal(parts[-1])
    except InvalidOperation:
        return None
    if amount <= 0 or amount > 999_999:
        return None
    label = " ".join(parts[:-1]).strip()
    if not label:
        return None
    return label, amount
