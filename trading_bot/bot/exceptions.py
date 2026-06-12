"""Application-specific exceptions."""


class BotError(Exception):
    """Base exception for recoverable bot errors."""


class ConfigurationError(BotError):
    """Raised when runtime configuration is missing or invalid."""


class BinanceAPIError(BotError):
    """Raised when Binance returns an error response."""


class NetworkError(BotError):
    """Raised when the API request cannot reach Binance."""
