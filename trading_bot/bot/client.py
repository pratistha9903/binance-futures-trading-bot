"""Signed REST client for Binance USDT-M Futures Testnet."""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

from trading_bot.bot.config import Settings
from trading_bot.bot.exceptions import BinanceAPIError, NetworkError


class BinanceFuturesClient:
    def __init__(
        self,
        settings: Settings,
        logger: logging.Logger,
        session: requests.Session | None = None,
    ) -> None:
        self.settings = settings
        self.logger = logger
        self.session = session or requests.Session()

    def create_order(self, params: dict[str, str]) -> dict[str, Any]:
        return self._signed_request("POST", "/fapi/v1/order", params)

    def create_algo_order(self, params: dict[str, str]) -> dict[str, Any]:
        return self._signed_request("POST", "/fapi/v1/algoOrder", params)

    def _signed_request(
        self,
        method: str,
        path: str,
        params: dict[str, str],
    ) -> dict[str, Any]:
        payload = {
            **params,
            "recvWindow": str(self.settings.recv_window),
            "timestamp": str(int(time.time() * 1000)),
        }
        query = urlencode(payload)
        signature = hmac.new(
            self.settings.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_payload = {**payload, "signature": signature}

        url = f"{self.settings.base_url}{path}"
        safe_payload = {key: value for key, value in signed_payload.items() if key != "signature"}
        self.logger.info("API request method=%s path=%s params=%s", method, path, safe_payload)

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=signed_payload,
                headers={"X-MBX-APIKEY": self.settings.api_key},
                timeout=self.settings.timeout,
            )
        except requests.RequestException as exc:
            self.logger.exception("Network failure method=%s path=%s", method, path)
            raise NetworkError(f"Network failure while calling Binance: {exc}") from exc

        response_text = response.text[:2000]
        self.logger.info(
            "API response status_code=%s body=%s",
            response.status_code,
            response_text,
        )

        try:
            data = response.json()
        except ValueError as exc:
            raise BinanceAPIError(
                f"Binance returned non-JSON response with status {response.status_code}."
            ) from exc

        if response.status_code >= 400:
            code = data.get("code", "unknown")
            message = data.get("msg", response_text)
            raise BinanceAPIError(f"Binance API error {code}: {message}")

        return data
