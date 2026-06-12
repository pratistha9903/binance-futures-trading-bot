"""Input validation helpers for orders."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re


SUPPORTED_SIDES = ("BUY", "SELL")
SUPPORTED_ORDER_TYPES = ("MARKET", "LIMIT", "STOP_LIMIT")
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")


def normalize_symbol(symbol: str) -> str:
    value = symbol.strip().upper()
    if not _SYMBOL_RE.fullmatch(value):
        raise ValueError("Symbol must be 5-20 uppercase letters/numbers, e.g. BTCUSDT.")
    return value


def validate_side(side: str) -> str:
    value = side.strip().upper()
    if value not in SUPPORTED_SIDES:
        raise ValueError("Side must be BUY or SELL.")
    return value


def validate_order_type(order_type: str) -> str:
    value = order_type.strip().upper().replace("-", "_")
    if value not in SUPPORTED_ORDER_TYPES:
        raise ValueError("Order type must be MARKET, LIMIT, or STOP_LIMIT.")
    return value


def parse_positive_decimal(value: str, field_name: str) -> Decimal:
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc

    if parsed <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")

    return parsed


def decimal_to_api_string(value: Decimal) -> str:
    return format(value.normalize(), "f")
