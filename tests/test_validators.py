from decimal import Decimal

import pytest

from trading_bot.bot.validators import (
    decimal_to_api_string,
    normalize_symbol,
    parse_positive_decimal,
    validate_order_type,
    validate_side,
)


def test_normalize_symbol_uppercases_valid_symbol():
    assert normalize_symbol("btcusdt") == "BTCUSDT"


def test_normalize_symbol_rejects_bad_symbol():
    with pytest.raises(ValueError):
        normalize_symbol("btc/usdt")


def test_validate_side():
    assert validate_side("buy") == "BUY"
    with pytest.raises(ValueError):
        validate_side("HOLD")


def test_validate_order_type():
    assert validate_order_type("limit") == "LIMIT"
    assert validate_order_type("stop-limit") == "STOP_LIMIT"
    with pytest.raises(ValueError):
        validate_order_type("STOP")


def test_parse_positive_decimal():
    assert parse_positive_decimal("0.001", "Quantity") == Decimal("0.001")
    with pytest.raises(ValueError):
        parse_positive_decimal("0", "Quantity")


def test_decimal_to_api_string_avoids_scientific_notation():
    assert decimal_to_api_string(Decimal("0.001000")) == "0.001"
