from trading_bot.web import render_page


def test_web_page_contains_order_form():
    html = render_page().decode("utf-8")

    assert "Futures Testnet Bot" in html
    assert 'name="symbol"' in html
    assert 'name="side"' in html
    assert 'name="type"' in html
    assert 'name="quantity"' in html
    assert "STOP_LIMIT" in html
    assert "Raw API Response" not in html
    assert "Log File" not in html
    assert "Signed REST" not in html


def test_web_response_hides_raw_payload():
    html = render_page(
        response={
            "orderId": 123,
            "status": "NEW",
            "executedQty": "0.001",
            "avgPrice": "64000",
        }
    ).decode("utf-8")

    assert "Order ID" in html
    assert "Raw API Response" not in html
    assert "<pre>" not in html


def test_web_page_escapes_messages():
    html = render_page(message="<bad>", is_error=True).decode("utf-8")

    assert "&lt;bad&gt;" in html
    assert "<bad>" not in html


def test_web_page_shows_order_history():
    html = render_page(
        history=[
            {
                "time": "10:30:00",
                "symbol": "BTCUSDT",
                "side": "SELL",
                "type": "LIMIT",
                "quantity": "0.001",
                "price": "60000",
                "status": "NEW",
                "order_id": "12345",
            }
        ]
    ).decode("utf-8")

    assert "Order History" in html
    assert "BTCUSDT" in html
    assert "SELL" in html
    assert "LIMIT" in html
    assert "12345" in html
