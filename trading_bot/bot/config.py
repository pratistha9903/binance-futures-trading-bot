"""Runtime configuration for Binance Futures Testnet access."""

from __future__ import annotations

import os
from dataclasses import dataclass

from trading_bot.bot.exceptions import ConfigurationError


DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


@dataclass(frozen=True)
class Settings:
    api_key: str
    api_secret: str
    base_url: str = DEFAULT_BASE_URL
    recv_window: int = 5000
    timeout: int = 10

    @classmethod
    def from_env(cls) -> "Settings":
        api_key = os.getenv("BINANCE_API_KEY", "").strip()
        api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
        base_url = os.getenv("BINANCE_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")

        if not api_key or not api_secret:
            raise ConfigurationError(
                "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET."
            )

        return cls(api_key=api_key, api_secret=api_secret, base_url=base_url)
