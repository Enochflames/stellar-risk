"""stellar-risk: volatility and Value-at-Risk analytics for Stellar DEX assets."""

__version__ = "0.1.0"

from .assets import Asset, parse_asset
from .fetch import fetch_candles
from .metrics import analyze, fit_garch, historical_cvar, historical_var, log_returns

__all__ = [
    "Asset",
    "analyze",
    "fetch_candles",
    "fit_garch",
    "historical_cvar",
    "historical_var",
    "log_returns",
    "parse_asset",
]
