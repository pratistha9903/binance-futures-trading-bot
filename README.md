# Binance Futures Testnet Trading Bot

A small Python CLI application for placing MARKET, LIMIT, and bonus STOP_LIMIT orders on Binance USDT-M Futures Testnet.

## Features

- Places MARKET and LIMIT orders on Binance Futures Testnet
- Bonus: supports STOP_LIMIT orders and an interactive guided CLI mode
- Bonus: includes a lightweight local web UI with form validation feedback
- Supports BUY and SELL sides
- Validates CLI input before sending requests
- Uses signed REST API requests against `https://testnet.binancefuture.com`
- Logs API requests, responses, and errors to files
- Keeps API/client code separate from CLI and order-building logic
- Includes unit tests for validation and request signing flow

## Project Structure

```text
trading_bot/
  bot/
    __init__.py
    client.py
    config.py
    exceptions.py
    logging_config.py
    orders.py
    validators.py
  cli.py
  web.py             # lightweight browser UI
logs/
  market_order_example.log
  limit_order_example.log
tests/
  test_orders.py
  test_validators.py
README.md
requirements.txt
.env
```

## Setup

1. Create and activate a virtual environment.

```bash
python -m venv .venv
.venv\Scripts\activate
```

On macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Create Binance Futures Testnet credentials:

- Register at the Binance Futures Testnet site
- Generate an API key and secret
- Make sure you use testnet credentials, not live Binance credentials

4. Configure environment variables.

```bash
copy .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_BASE_URL=https://testnet.binancefuture.com
```

## How To Run

Run commands from the repository root.

### MARKET BUY Example

```bash
python -m trading_bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### MARKET SELL Example

```bash
python -m trading_bot.cli --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### LIMIT BUY Example

```bash
python -m trading_bot.cli --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000
```

### LIMIT SELL Example

```bash
python -m trading_bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 120000
```

### Bonus STOP_LIMIT Example

`STOP_LIMIT` is sent to Binance Futures as a conditional algo `STOP` order with both a limit `price` and trigger `triggerPrice`.

```bash
python -m trading_bot.cli --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.001 --price 59000 --stop-price 60000
```

### Bonus Interactive CLI

Use this if you prefer menus and guided prompts instead of typing every flag.

```bash
python -m trading_bot.cli --interactive
```

### Bonus Lightweight Web UI

Run the local browser UI:

```bash
python -m trading_bot.web
```

Then open:

```text
http://127.0.0.1:8000
```

The UI lets you choose symbol, side, order type, quantity, limit price, and stop trigger price. It uses the same validation and Binance client code as the CLI.

## Output

The CLI prints:

- Order request summary
- Order response details: `orderId`, `status`, `executedQty`, and `avgPrice` when available
- Success or failure message

Example:

```text
Order Request
Symbol: BTCUSDT
Side: BUY
Type: MARKET
Quantity: 0.001

Order Response
orderId: 123456789
status: FILLED
executedQty: 0.001
avgPrice: 64000.10

SUCCESS: Order accepted by Binance Futures Testnet.
```

## Logs

Runtime logs are written to:

```text
logs/trading_bot.log
```

This repository also includes example log files:

- `logs/market_order_example.log`
- `logs/limit_order_example.log`

Those example files show the expected logging format. Replace them with real logs after submitting successful testnet MARKET and LIMIT orders using your own credentials.

## Run Tests

```bash
pytest
```

## Assumptions

- This project uses Binance USDT-M Futures Testnet only.
- MARKET orders do not require a price.
- LIMIT orders require `--price` and use `GTC` time-in-force.
- STOP_LIMIT orders require `--price` and `--stop-price`, then use Binance Futures algo order type `STOP`.
- The web UI is local only and runs with Python's built-in HTTP server.
- Credentials are read from environment variables or `.env`.
- API secrets are never printed or logged.

## Troubleshooting

- `Missing API credentials`: check `.env` or environment variables.
- `Binance API error`: inspect `logs/trading_bot.log` for the API response.
- `Network error`: verify your internet connection and the Binance Futures Testnet status.
- `Invalid quantity/price`: use positive numeric values accepted by the selected symbol.
