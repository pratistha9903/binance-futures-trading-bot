"""Order request model and order placement orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from trading_bot.bot.validators import (
    decimal_to_api_string,
    normalize_symbol,
    parse_positive_decimal,
    validate_order_type,
    validate_side,
)


class OrderClient(Protocol):
    def create_order(self, params: dict[str, str]) -> dict:
        """Create an order and return the Binance response."""

    def create_algo_order(self, params: dict[str, str]) -> dict:
        """Create an algo order and return the Binance response."""


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    stop_price: Decimal | None = None

    @classmethod
    def from_cli(
        cls,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: str | None = None,
        stop_price: str | None = None,
    ) -> "OrderRequest":
        normalized_type = validate_order_type(order_type)
        parsed_price = parse_positive_decimal(price, "Price") if price else None
        parsed_stop_price = (
            parse_positive_decimal(stop_price, "Stop price") if stop_price else None
        )

        if normalized_type in {"LIMIT", "STOP_LIMIT"} and parsed_price is None:
            raise ValueError(f"Price is required for {normalized_type} orders.")

        if normalized_type == "MARKET" and parsed_price is not None:
            raise ValueError("Price is not allowed for MARKET orders.")

        if normalized_type == "STOP_LIMIT" and parsed_stop_price is None:
            raise ValueError("Stop price is required for STOP_LIMIT orders.")

        if normalized_type != "STOP_LIMIT" and parsed_stop_price is not None:
            raise ValueError("Stop price is only allowed for STOP_LIMIT orders.")

        return cls(
            symbol=normalize_symbol(symbol),
            side=validate_side(side),
            order_type=normalized_type,
            quantity=parse_positive_decimal(quantity, "Quantity"),
            price=parsed_price,
            stop_price=parsed_stop_price,
        )

    def to_api_params(self) -> dict[str, str]:
        params = {
            "symbol": self.symbol,
            "side": self.side,
            "type": "STOP" if self.order_type == "STOP_LIMIT" else self.order_type,
            "quantity": decimal_to_api_string(self.quantity),
        }

        if self.order_type in {"LIMIT", "STOP_LIMIT"}:
            params["price"] = decimal_to_api_string(self.price)  # type: ignore[arg-type]
            params["timeInForce"] = "GTC"

        if self.order_type == "STOP_LIMIT":
            params["algoType"] = "CONDITIONAL"
            params["triggerPrice"] = decimal_to_api_string(self.stop_price)  # type: ignore[arg-type]

        return params


def place_order(client: OrderClient, order: OrderRequest) -> dict:
    if order.order_type == "STOP_LIMIT":
        return client.create_algo_order(order.to_api_params())
    return client.create_order(order.to_api_params())
