"""Lightweight web UI for the Binance Futures Testnet trading bot."""

from __future__ import annotations

from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
import argparse
import json
from datetime import datetime

from dotenv import load_dotenv

from trading_bot.bot.client import BinanceFuturesClient
from trading_bot.bot.config import Settings
from trading_bot.bot.exceptions import BinanceAPIError, BotError, ConfigurationError
from trading_bot.bot.logging_config import configure_logging
from trading_bot.bot.orders import OrderRequest, place_order
from trading_bot.bot.validators import SUPPORTED_ORDER_TYPES, SUPPORTED_SIDES


HISTORY_PATH = Path("logs/order_history.json")
MAX_HISTORY_ITEMS = 20


STYLE = """
:root {
  --bg: #082f63;
  --panel: #f8fbff;
  --panel-blue: #0e3f7d;
  --ink: #10223f;
  --muted: #6683a8;
  --line: #b8cbe5;
  --brand: #36d1ff;
  --accent: #f7c948;
  --buy: #11a97d;
  --sell: #e34f5f;
  --info: #1d6fe8;
  --dark: #061b35;
}
body {
  margin: 0;
  font-family: Inter, Arial, Helvetica, sans-serif;
  color: var(--ink);
  background:
    linear-gradient(135deg, #061b35 0, #0c3f80 45%, #1062a8 100%);
  min-height: 100vh;
}
header {
  color: #ffffff;
  padding: 30px 32px 24px;
}
main {
  max-width: 1320px;
  margin: 0 auto;
  padding: 0 20px 42px;
}
.topbar {
  max-width: 1320px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.headline {
  display: grid;
  gap: 4px;
}
.title-kicker {
  color: #77dfff;
  font-size: 12px;
  font-weight: 900;
  letter-spacing: 0;
  text-transform: uppercase;
}
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.mark {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--brand), #7cdbff);
  color: #062144;
  display: grid;
  place-items: center;
  font-weight: 900;
  box-shadow: 0 14px 30px rgba(54, 209, 255, 0.25);
}
.env-pill {
  border: 1px solid rgba(188, 229, 255, 0.35);
  border-radius: 999px;
  padding: 9px 13px;
  color: #e8f7ff;
  font-size: 13px;
  font-weight: 800;
  background: rgba(255, 255, 255, 0.12);
}
.layout {
  display: grid;
  grid-template-columns: minmax(320px, 400px) minmax(360px, 1fr) minmax(280px, 340px);
  gap: 24px;
  align-items: start;
}
.command-strip {
  display: grid;
  grid-template-columns: 1.4fr 1fr 1fr;
  gap: 16px;
  margin: 0 0 24px;
}
.command-card {
  border: 1px solid rgba(178, 223, 255, 0.34);
  border-radius: 8px;
  background: rgba(245, 251, 255, 0.92);
  box-shadow: 0 22px 48px rgba(2, 20, 44, 0.22);
  padding: 16px 18px;
}
.command-card span {
  color: #5c7ca3;
  display: block;
  font-size: 12px;
  font-weight: 900;
  text-transform: uppercase;
}
.command-card strong {
  color: #0b3f7d;
  display: block;
  font-size: 18px;
  margin-top: 7px;
}
.panel {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  box-shadow: 0 24px 60px rgba(3, 18, 38, 0.26);
}
.ticket {
  padding: 22px;
  border-top: 4px solid var(--brand);
}
.ticket-banner {
  border: 1px solid #c0ddfb;
  border-radius: 8px;
  background: linear-gradient(135deg, #e9f7ff, #ffffff);
  margin-bottom: 18px;
  padding: 14px;
}
.ticket-banner span {
  color: #0b66c3;
  display: block;
  font-size: 12px;
  font-weight: 900;
  text-transform: uppercase;
}
.ticket-banner strong {
  color: #092e63;
  display: block;
  font-size: 17px;
  margin-top: 5px;
}
.flow {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin: 16px 0 4px;
}
.flow-step {
  border: 1px solid #c5d8ef;
  border-radius: 8px;
  background: #f3f9ff;
  padding: 10px;
  text-align: center;
}
.flow-step span {
  color: #0b66c3;
  display: block;
  font-size: 11px;
  font-weight: 900;
  text-transform: uppercase;
}
.flow-step strong {
  color: #123d6f;
  display: block;
  font-size: 12px;
  margin-top: 4px;
}
.response-panel {
  overflow: hidden;
  border-top: 4px solid #7cdbff;
}
.history-panel {
  overflow: hidden;
  border-top: 4px solid var(--accent);
}
.response-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 22px 22px 0;
}
h1, h2 {
  margin: 0;
}
h1 {
  font-size: 30px;
  letter-spacing: 0;
}
h2 {
  color: #0b2850;
  font-size: 20px;
}
label {
  display: block;
  font-size: 13px;
  font-weight: 700;
  margin: 16px 0 7px;
  color: #24466f;
}
input, select {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid #b6cae4;
  border-radius: 6px;
  padding: 12px;
  font-size: 15px;
  color: var(--ink);
  background: #f6fbff;
}
input:focus, select:focus {
  outline: 3px solid rgba(54, 209, 255, 0.22);
  border-color: var(--brand);
  background: #ffffff;
}
.field-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
button {
  width: 100%;
  margin-top: 20px;
  border: 0;
  border-radius: 6px;
  background: linear-gradient(135deg, #0b57c2, #0097d7);
  color: #ffffff;
  padding: 13px 14px;
  font-size: 15px;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 14px 24px rgba(0, 115, 210, 0.24);
}
button:hover {
  background: linear-gradient(135deg, #06479f, #007fb8);
}
.message {
  border-radius: 6px;
  padding: 12px 14px;
  margin: 18px 22px 0;
  font-weight: 700;
}
.success {
  background: #e8f7f4;
  color: #05603a;
  border: 1px solid #a8dfc6;
}
.error {
  background: #fff1f0;
  color: #912018;
  border: 1px solid #f3b2ad;
}
.badge {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  border-radius: 999px;
  padding: 0 11px;
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
  background: #e5f5ff;
  color: #075c95;
}
.badge.success {
  background: #dcfae6;
  border: 1px solid #abefc6;
  color: #067647;
}
.badge.error {
  background: #fee4e2;
  border: 1px solid #fecdca;
  color: #b42318;
}
.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  border-top: 1px solid #c5d8ef;
  border-bottom: 1px solid #c5d8ef;
  margin-top: 20px;
  background: #f2f8ff;
}
.summary-item {
  padding: 16px 18px;
  border-right: 1px solid #c5d8ef;
}
.summary-item:last-child {
  border-right: 0;
}
.summary-item span,
.metric span {
  display: block;
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
}
.summary-item strong,
.metric strong {
  display: block;
  margin-top: 7px;
  font-size: 16px;
  overflow-wrap: anywhere;
}
.metrics {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
  padding: 22px;
}
.metric {
  border: 1px solid #bfd4ed;
  border-radius: 8px;
  padding: 16px;
  background: linear-gradient(180deg, #ffffff, #f0f7ff);
}
dl {
  display: grid;
  grid-template-columns: 140px 1fr;
  gap: 10px 14px;
  margin: 0;
  padding: 0 22px 22px;
}
dt {
  color: var(--muted);
  font-weight: 700;
}
dd {
  margin: 0;
  overflow-wrap: anywhere;
}
pre {
  margin: 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  background: #0b1220;
  color: #e5e7eb;
  padding: 18px 22px;
  max-height: 320px;
  overflow: auto;
}
.empty {
  margin: 0;
  padding: 28px 22px 34px;
  color: var(--muted);
  background: #f4f9ff;
}
.empty-card {
  border: 1px dashed #a9c7e9;
  border-radius: 8px;
  background: linear-gradient(135deg, #f8fbff, #eef7ff);
  margin: 22px;
  padding: 22px;
}
.empty-card strong {
  color: #0b3f7d;
  display: block;
  font-size: 18px;
  margin-bottom: 7px;
}
.empty-card span {
  color: var(--muted);
  display: block;
  font-size: 14px;
}
.history-list {
  display: grid;
  gap: 12px;
  padding: 18px 18px 22px;
}
.history-item {
  border: 1px solid #bfd4ed;
  border-radius: 8px;
  background: linear-gradient(180deg, #ffffff, #f1f7ff);
  padding: 14px;
  box-shadow: 0 10px 24px rgba(10, 54, 105, 0.08);
}
.history-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}
.side-chip {
  border-radius: 999px;
  color: #ffffff;
  display: inline-flex;
  align-items: center;
  min-height: 25px;
  padding: 0 10px;
  font-size: 12px;
  font-weight: 900;
}
.side-buy {
  background: var(--buy);
}
.side-sell {
  background: var(--sell);
}
.history-time {
  color: var(--muted);
  font-size: 12px;
  font-weight: 700;
}
.history-symbol {
  font-size: 16px;
  font-weight: 900;
  margin-bottom: 8px;
  color: #0b3f7d;
}
.history-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.history-meta span {
  color: var(--muted);
  display: block;
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
}
.history-meta strong {
  display: block;
  font-size: 13px;
  margin-top: 3px;
  overflow-wrap: anywhere;
}
@media (max-width: 760px) {
  .layout {
    grid-template-columns: 1fr;
  }
  .command-strip,
  .summary-grid,
  .metrics,
  .field-grid,
  .flow {
    grid-template-columns: 1fr;
  }
  .summary-item {
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }
  .summary-item:last-child {
    border-bottom: 0;
  }
  header {
    padding: 20px;
  }
}
"""


def render_page(
    message: str = "",
    is_error: bool = False,
    response: dict | None = None,
    form: dict | None = None,
    history: list[dict] | None = None,
) -> bytes:
    form = form or {}
    response = response or {}
    history = history if history is not None else load_history()
    selected_type = form.get("type", "MARKET")
    selected_side = form.get("side", "BUY")
    selected_symbol = form.get("symbol", "BTCUSDT")
    selected_quantity = form.get("quantity", "0.001")
    status_value = (
        response.get("status")
        or response.get("algoStatus")
        or ("ERROR" if is_error else "READY")
    )
    badge_kind = "error" if is_error else "success" if response else ""
    message_html = ""
    if message:
        kind = "error" if is_error else "success"
        message_html = f'<div class="message {kind}">{escape(message)}</div>'

    metrics = {
        "Order ID": response.get("orderId") or response.get("algoId") or "-",
        "Status": status_value,
        "Executed Qty": response.get("executedQty", "-"),
        "Avg Price": response.get("avgPrice", "-"),
    }
    metrics_html = "".join(
        f'<div class="metric"><span>{escape(label)}</span><strong>{escape(str(value))}</strong></div>'
        for label, value in metrics.items()
    )

    response_rows = "".join(
        f"<dt>{escape(key)}</dt><dd>{escape(str(response.get(key, '')))}</dd>"
        for key in (
            "orderId",
            "status",
            "executedQty",
            "avgPrice",
            "algoId",
            "algoStatus",
            "orderType",
            "triggerPrice",
        )
        if response.get(key) not in (None, "")
    )
    response_html = (
        f'<div class="metrics">{metrics_html}</div><dl>{response_rows}</dl>'
        if response
        else '<div class="empty-card"><strong>Awaiting Order</strong><span>Submit a MARKET, LIMIT, or STOP_LIMIT order to see confirmation details here.</span></div>'
    )
    history_html = render_history(history)

    side_options = "".join(
        option_tag(side, form.get("side", "BUY")) for side in SUPPORTED_SIDES
    )
    type_options = "".join(
        option_tag(order_type, form.get("type", "MARKET"))
        for order_type in SUPPORTED_ORDER_TYPES
    )

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Trading Bot UI</title>
  <style>{STYLE}</style>
</head>
<body>
  <header>
    <div class="topbar">
      <div class="brand">
        <div class="mark">B</div>
        <div class="headline">
          <span class="title-kicker">Trading Dashboard</span>
          <h1>Futures Testnet Bot</h1>
        </div>
      </div>
      <div class="env-pill">Demo Trading</div>
    </div>
  </header>
  <main>
    <div class="command-strip">
      <div class="command-card"><span>Supported Orders</span><strong>MARKET / LIMIT / STOP_LIMIT</strong></div>
      <div class="command-card"><span>Session Orders</span><strong>{len(history)}</strong></div>
      <div class="command-card"><span>Current State</span><strong>{escape(str(status_value))}</strong></div>
    </div>
    <div class="layout">
      <section class="panel ticket">
        <div class="ticket-banner">
          <span>Order Ticket</span>
          <strong>Validate, submit, and track every test order.</strong>
        </div>
        <h2>Place Order</h2>
        <form method="post" action="/">
          <div class="field-grid">
            <div>
              <label for="symbol">Symbol</label>
              <input id="symbol" name="symbol" value="{escape(selected_symbol)}">
            </div>
            <div>
              <label for="quantity">Quantity</label>
              <input id="quantity" name="quantity" value="{escape(selected_quantity)}">
            </div>
          </div>

          <div class="field-grid">
            <div>
              <label for="side">Side</label>
              <select id="side" name="side">{side_options}</select>
            </div>
            <div>
              <label for="type">Order Type</label>
              <select id="type" name="type">{type_options}</select>
            </div>
          </div>

          <div class="field-grid">
            <div>
              <label for="price">Limit Price</label>
              <input id="price" name="price" value="{escape(form.get('price', ''))}">
            </div>
            <div>
              <label for="stop_price">Stop Trigger Price</label>
              <input id="stop_price" name="stop_price" value="{escape(form.get('stop_price', ''))}">
            </div>
          </div>

          <button type="submit">Place Testnet Order</button>
        </form>
        <div class="flow">
          <div class="flow-step"><span>01</span><strong>Validate</strong></div>
          <div class="flow-step"><span>02</span><strong>Submit</strong></div>
          <div class="flow-step"><span>03</span><strong>Track</strong></div>
        </div>
      </section>
      <section class="panel response-panel">
        <div class="response-header">
          <h2>Order Response</h2>
          <span class="badge {badge_kind}">{escape(str(status_value))}</span>
        </div>
        <div class="summary-grid">
          <div class="summary-item"><span>Symbol</span><strong>{escape(selected_symbol)}</strong></div>
          <div class="summary-item"><span>Side</span><strong>{escape(selected_side)}</strong></div>
          <div class="summary-item"><span>Type</span><strong>{escape(selected_type)}</strong></div>
          <div class="summary-item"><span>Quantity</span><strong>{escape(selected_quantity)}</strong></div>
        </div>
        {message_html}
        {response_html}
      </section>
      <section class="panel history-panel">
        <div class="response-header">
          <h2>Order History</h2>
          <span class="badge">{len(history)}</span>
        </div>
        {history_html}
      </section>
    </div>
  </main>
</body>
</html>"""
    return html.encode("utf-8")


def option_tag(value: str, selected_value: str) -> str:
    selected = " selected" if value == selected_value else ""
    return f'<option value="{escape(value)}"{selected}>{escape(value)}</option>'


def load_history() -> list[dict]:
    if not HISTORY_PATH.exists():
        return []

    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, dict)][:MAX_HISTORY_ITEMS]


def save_history(history: list[dict]) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(history[:MAX_HISTORY_ITEMS], indent=2),
        encoding="utf-8",
    )


def add_history_item(
    form: dict,
    status: str,
    response: dict | None = None,
    error: str = "",
) -> list[dict]:
    response = response or {}
    history = load_history()
    history.insert(
        0,
        {
            "time": datetime.now().strftime("%H:%M:%S"),
            "symbol": form.get("symbol", ""),
            "side": form.get("side", ""),
            "type": form.get("type", ""),
            "quantity": form.get("quantity", ""),
            "price": form.get("price", ""),
            "stop_price": form.get("stop_price", ""),
            "status": status,
            "order_id": response.get("orderId") or response.get("algoId") or "",
            "error": error,
        },
    )
    save_history(history)
    return history[:MAX_HISTORY_ITEMS]


def render_history(history: list[dict]) -> str:
    if not history:
        return '<div class="empty-card"><strong>No History Yet</strong><span>BUY and SELL attempts will appear here with status, price, and order id.</span></div>'

    items = []
    for entry in history[:MAX_HISTORY_ITEMS]:
        side = str(entry.get("side", "")).upper()
        side_class = "side-buy" if side == "BUY" else "side-sell"
        price = entry.get("price") or "-"
        if entry.get("stop_price"):
            price = f"{price} / stop {entry.get('stop_price')}"
        order_id = entry.get("order_id") or entry.get("error") or "-"
        items.append(
            f"""<div class="history-item">
  <div class="history-top">
    <span class="side-chip {side_class}">{escape(side or '-')}</span>
    <span class="history-time">{escape(str(entry.get('time', '')))}</span>
  </div>
  <div class="history-symbol">{escape(str(entry.get('symbol', '-')))}</div>
  <div class="history-meta">
    <div><span>Type</span><strong>{escape(str(entry.get('type', '-')))}</strong></div>
    <div><span>Status</span><strong>{escape(str(entry.get('status', '-')))}</strong></div>
    <div><span>Qty</span><strong>{escape(str(entry.get('quantity', '-')))}</strong></div>
    <div><span>Price</span><strong>{escape(str(price))}</strong></div>
    <div><span>ID / Error</span><strong>{escape(str(order_id))}</strong></div>
  </div>
</div>"""
        )

    return '<div class="history-list">' + "".join(items) + "</div>"


class TradingBotHandler(BaseHTTPRequestHandler):
    logger = configure_logging()

    def do_GET(self) -> None:
        self.send_html(render_page())

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8")
        form = {key: values[0] for key, values in parse_qs(raw_body).items()}

        try:
            order = OrderRequest.from_cli(
                symbol=form.get("symbol", ""),
                side=form.get("side", ""),
                order_type=form.get("type", ""),
                quantity=form.get("quantity", ""),
                price=form.get("price") or None,
                stop_price=form.get("stop_price") or None,
            )
            settings = Settings.from_env()
            client = BinanceFuturesClient(settings=settings, logger=self.logger)
            response = place_order(client, order)
            history = add_history_item(
                form=form,
                status=str(
                    response.get("status")
                    or response.get("algoStatus")
                    or "ACCEPTED"
                ),
                response=response,
            )
            html = render_page(
                message="Order accepted by Binance Futures Testnet.",
                response=response,
                form=form,
                history=history,
            )
        except (ConfigurationError, BinanceAPIError, BotError, ValueError) as exc:
            self.logger.exception("Web order placement failed: %s", exc)
            history = add_history_item(form=form, status="FAILED", error=str(exc))
            html = render_page(
                message=str(exc),
                is_error=True,
                form=form,
                history=history,
            )

        self.send_html(html)

    def send_html(self, content: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        self.logger.info("Web UI: " + format, *args)


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run the lightweight trading bot UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    server = ThreadingHTTPServer((args.host, args.port), TradingBotHandler)
    print(f"Trading Bot UI running at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Trading Bot UI.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
