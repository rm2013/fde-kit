"""Decimal helpers for money. Never use floats for currency."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENTS = Decimal("0.01")


def as_money(value: str | int | Decimal) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"not a numeric money value: {value!r}") from None
    if not amount.is_finite():
        raise ValueError(f"not a finite money value: {value!r}")
    return amount.quantize(CENTS, rounding=ROUND_HALF_UP)


def percent(part: Decimal, whole: Decimal) -> Decimal:
    if whole == 0:
        raise ZeroDivisionError("percent of a zero whole is undefined")
    return (part / whole * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
