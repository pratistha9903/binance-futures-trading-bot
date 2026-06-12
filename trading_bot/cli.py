"""Command-line interface for the Binance Futures Testnet trading bot."""

from __future__ import annotations

import argparse
import sys

from dotenv import load_dotenv

from trading_bot.bot.client import BinanceFuturesClient
from trading_bot.bot.config import Settings
from trading_bot.bot.exceptions import BinanceAPIError, BotError, ConfigurationError
from trading_bot.bot.logging_config import configure_logging
from trading_bot.bot.orders import OrderRequest, place_order
from trading_bot.bot.validators import SUPPORTED_ORDER_TYPES, SUPPORTED_SIDES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place orders on Binance Futures Testnet.",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Open a guided prompt flow instead of passing all arguments.",
    )
    parser.add_argument("--symbol", help="Trading symbol, e.g. BTCUSDT")
    parser.add_argument("--side", choices=SUPPORTED_SIDES, help="BUY or SELL")
    parser.add_argument(
        "--type",
        choices=SUPPORTED_ORDER_TYPES,
        help="Order type: MARKET, LIMIT, or STOP_LIMIT",
    )
    parser.add_argument("--quantity", help="Positive order quantity")
    parser.add_argument("--price", help="Positive price. Required for LIMIT orders.")
    parser.add_argument(
        "--stop-price",
        help="Positive trigger price. Required for STOP_LIMIT orders.",
    )
    return parser


def print_request_summary(order: OrderRequest) -> None:
    print("Order Request")
    print(f"Symbol: {order.symbol}")
    print(f"Side: {order.side}")
    print(f"Type: {order.order_type}")
    print(f"Quantity: {order.quantity}")
    if order.price is not None:
        print(f"Price: {order.price}")
    if order.stop_price is not None:
        print(f"Stop Price: {order.stop_price}")
    print()


def print_response(response: dict) -> None:
    print("Order Response")
    for field in (
        "orderId",
        "status",
        "executedQty",
        "avgPrice",
        "algoId",
        "algoStatus",
        "orderType",
        "triggerPrice",
    ):
        value = response.get(field)
        if value not in (None, ""):
            print(f"{field}: {value}")
    print()
    print("SUCCESS: Order accepted by Binance Futures Testnet.")


def choose_from_menu(title: str, options: tuple[str, ...]) -> str:
    while True:
        print(title)
        for index, option in enumerate(options, start=1):
            print(f"{index}. {option}")
        choice = input("Choose option number: ").strip()
        if choice.isdigit():
            selected = int(choice)
            if 1 <= selected <= len(options):
                return options[selected - 1]
        print("Invalid choice. Enter one of the menu numbers.")
        print()


def prompt_required(label: str, default: str | None = None) -> str:
    while True:
        suffix = f" [{default}]" if default else ""
        value = input(f"{label}{suffix}: ").strip()
        if value:
            return value
        if default:
            return default
        print(f"{label} is required.")
        print()


def prompt_for_order() -> OrderRequest:
    print("Interactive Order Entry")
    print("Press Ctrl+C to cancel.")
    print()

    while True:
        symbol = prompt_required("Symbol", "BTCUSDT")
        side = choose_from_menu("Side", SUPPORTED_SIDES)
        order_type = choose_from_menu("Order Type", SUPPORTED_ORDER_TYPES)
        quantity = prompt_required("Quantity")
        price = None
        stop_price = None

        if order_type in {"LIMIT", "STOP_LIMIT"}:
            price = prompt_required("Limit price")
        if order_type == "STOP_LIMIT":
            stop_price = prompt_required("Stop trigger price")

        try:
            return OrderRequest.from_cli(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
        except ValueError as exc:
            print(f"Invalid input: {exc}")
            print("Please try again.")
            print()


def order_from_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> OrderRequest:
    missing = [
        name
        for name in ("symbol", "side", "type", "quantity")
        if getattr(args, name) is None
    ]
    if missing:
        parser.error(
            "missing required arguments: "
            + ", ".join(f"--{name.replace('_', '-')}" for name in missing)
            + " or use --interactive"
        )

    return OrderRequest.from_cli(
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    logger = configure_logging()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        order = prompt_for_order() if args.interactive else order_from_args(args, parser)
        settings = Settings.from_env()
        print_request_summary(order)
        client = BinanceFuturesClient(settings=settings, logger=logger)
        response = place_order(client, order)
        print_response(response)
        return 0
    except (ConfigurationError, BinanceAPIError, BotError, ValueError) as exc:
        logger.exception("Order placement failed: %s", exc)
        print(f"FAILURE: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
