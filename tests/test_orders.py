import pytest

from trading_bot.bot.orders import OrderRequest, place_order


class FakeClient:
    def __init__(self):
        self.params = None
        self.algo_params = None

    def create_order(self, params):
        self.params = params
        return {
            "orderId": 123,
            "status": "NEW",
            "executedQty": "0",
            "avgPrice": "0.00000",
        }

    def create_algo_order(self, params):
        self.algo_params = params
        return {
            "algoId": 456,
            "algoStatus": "NEW",
            "orderType": "STOP",
        }


def test_market_order_params():
    order = OrderRequest.from_cli("BTCUSDT", "BUY", "MARKET", "0.001")
    assert order.to_api_params() == {
        "symbol": "BTCUSDT",
        "side": "BUY",
        "type": "MARKET",
        "quantity": "0.001",
    }


def test_limit_order_params_include_price_and_gtc():
    order = OrderRequest.from_cli("BTCUSDT", "SELL", "LIMIT", "0.001", "120000")
    assert order.to_api_params() == {
        "symbol": "BTCUSDT",
        "side": "SELL",
        "type": "LIMIT",
        "quantity": "0.001",
        "price": "120000",
        "timeInForce": "GTC",
    }


def test_stop_limit_order_maps_to_binance_stop_params():
    order = OrderRequest.from_cli(
        "BTCUSDT",
        "SELL",
        "STOP_LIMIT",
        "0.001",
        price="59000",
        stop_price="60000",
    )
    assert order.to_api_params() == {
        "symbol": "BTCUSDT",
        "side": "SELL",
        "type": "STOP",
        "quantity": "0.001",
        "price": "59000",
        "timeInForce": "GTC",
        "algoType": "CONDITIONAL",
        "triggerPrice": "60000",
    }


def test_limit_requires_price():
    with pytest.raises(ValueError, match="Price is required"):
        OrderRequest.from_cli("BTCUSDT", "BUY", "LIMIT", "0.001")


def test_market_rejects_price():
    with pytest.raises(ValueError, match="Price is not allowed"):
        OrderRequest.from_cli("BTCUSDT", "BUY", "MARKET", "0.001", "120000")


def test_stop_limit_requires_stop_price():
    with pytest.raises(ValueError, match="Stop price is required"):
        OrderRequest.from_cli("BTCUSDT", "SELL", "STOP_LIMIT", "0.001", "59000")


def test_place_order_uses_client():
    client = FakeClient()
    order = OrderRequest.from_cli("ETHUSDT", "BUY", "MARKET", "0.01")
    response = place_order(client, order)

    assert response["orderId"] == 123
    assert client.params["symbol"] == "ETHUSDT"


def test_place_stop_limit_uses_algo_endpoint():
    client = FakeClient()
    order = OrderRequest.from_cli(
        "BTCUSDT",
        "SELL",
        "STOP_LIMIT",
        "0.001",
        price="59000",
        stop_price="60000",
    )
    response = place_order(client, order)

    assert response["algoId"] == 456
    assert client.algo_params["algoType"] == "CONDITIONAL"
    assert client.params is None
