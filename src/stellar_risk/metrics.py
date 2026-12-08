"""Return, volatility and tail-risk metrics for Stellar DEX price series."""

from __future__ import annotations

import warnings
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy import stats

# Crypto markets trade every day.
PERIODS_PER_YEAR = {"1m": 525_600, "5m": 105_120, "15m": 35_040, "1h": 8_760, "1d": 365, "1w": 52}


def log_returns(prices: pd.Series) -> pd.Series:
    """Log returns of a price series, dropping non-positive prices."""
    p = prices.astype(float)
    p = p[p > 0]
    return np.log(p).diff().dropna().rename("log_return")


def coverage(candles: pd.DataFrame, resolution_ms: int) -> float:
    """Share of expected periods that actually had trades (1.0 = no gaps)."""
    if len(candles) < 2:
        return float(len(candles))
    span = (candles.index[-1] - candles.index[0]).total_seconds() * 1000
    expected = span / resolution_ms + 1
    return float(min(1.0, len(candles) / expected))


def realized_volatility(returns: pd.Series, periods_per_year: int) -> float:
    """Annualized standard deviation of returns."""
    return float(returns.std(ddof=1) * np.sqrt(periods_per_year))


def historical_var(returns: pd.Series, alpha: float = 0.05) -> float:
    """Historical Value-at-Risk as a positive loss fraction."""
    return float(-np.quantile(returns, alpha))


def historical_cvar(returns: pd.Series, alpha: float = 0.05) -> float:
    """Historical Conditional VaR (expected shortfall) as a positive loss fraction."""
    cutoff = np.quantile(returns, alpha)
    tail = returns[returns <= cutoff]
    return float(-tail.mean())


@dataclass
class GarchResult:
    omega: float
    alpha: float
    beta: float
    persistence: float
    nu: float | None
    next_vol: float          # one-step-ahead conditional volatility (return units)
    parametric_var: float    # one-step-ahead VaR from the GARCH forecast
    parametric_cvar: float
    conditional_vol: pd.Series
    aic: float

    def summary(self) -> dict:
        d = asdict(self)
        d.pop("conditional_vol")
        return d


def fit_garch(returns: pd.Series, alpha: float = 0.05, dist: str = "t") -> GarchResult:
    """Fit a GARCH(1,1) with constant mean and return 1-step-ahead risk.

    Returns are scaled by 100 for numerical stability and scaled back.
    """
    from arch import arch_model

    if len(returns) < 30:
        raise ValueError(f"Need at least 30 returns to fit GARCH, got {len(returns)}.")

    scaled = returns * 100
    model = arch_model(scaled, mean="Constant", vol="GARCH", p=1, q=1, dist=dist, rescale=False)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = model.fit(disp="off")

    p = res.params
    mu = float(p["mu"]) / 100
    fc = res.forecast(horizon=1, reindex=False)
    sigma = float(np.sqrt(fc.variance.values[-1, 0])) / 100

    nu = float(p["nu"]) if "nu" in p else None
    if nu is not None:
        # Standardised Student-t (unit variance) quantile and tail mean.
        scale = np.sqrt((nu - 2) / nu)
        q = stats.t.ppf(alpha, nu) * scale
        es = -(stats.t.pdf(stats.t.ppf(alpha, nu), nu) / alpha) * ((nu + stats.t.ppf(alpha, nu) ** 2) / (nu - 1)) * scale
    else:
        q = stats.norm.ppf(alpha)
        es = -stats.norm.pdf(q) / alpha

    return GarchResult(
        omega=float(p["omega"]),
        alpha=float(p["alpha[1]"]),
        beta=float(p["beta[1]"]),
        persistence=float(p["alpha[1]"] + p["beta[1]"]),
        nu=nu,
        next_vol=sigma,
        parametric_var=float(-(mu + q * sigma)),
        parametric_cvar=float(-(mu + es * sigma)),
        conditional_vol=(res.conditional_volatility / 100).rename("conditional_vol"),
        aic=float(res.aic),
    )


@dataclass
class RiskReport:
    pair: str
    resolution: str
    n_candles: int
    coverage: float
    start: str
    end: str
    last_price: float
    total_return: float
    realized_vol_annual: float
    hist_var: float
    hist_cvar: float
    confidence: float
    garch: dict | None
    warnings: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def analyze(
    candles: pd.DataFrame,
    *,
    pair: str,
    resolution: str = "1d",
    alpha: float = 0.05,
    garch: bool = True,
    dist: str = "t",
) -> tuple[RiskReport, GarchResult | None]:
    """Run the full risk analysis on a candles DataFrame from :func:`fetch_candles`."""
    from .fetch import RESOLUTIONS

    notes: list[str] = []
    if candles.empty:
        raise ValueError(f"No trades found for {pair} in this window.")

    rets = log_returns(candles["close"])
    if len(rets) < 2:
        raise ValueError(f"Only {len(candles)} candle(s) for {pair}; widen the window.")

    cov = coverage(candles, RESOLUTIONS[resolution])
    if cov < 0.8:
        notes.append(
            f"Only {cov:.0%} of periods had trades; returns span gaps, so risk may be understated (illiquid pair)."
        )

    g: GarchResult | None = None
    if garch:
        try:
            g = fit_garch(rets, alpha=alpha, dist=dist)
            if g.persistence >= 1:
                notes.append("GARCH persistence >= 1 (non-stationary); treat forecasts with caution.")
        except Exception as exc:  # noqa: BLE001 - report, don't crash the CLI
            notes.append(f"GARCH fit skipped: {exc}")

    report = RiskReport(
        pair=pair,
        resolution=resolution,
        n_candles=len(candles),
        coverage=round(cov, 4),
        start=candles.index[0].isoformat(),
        end=candles.index[-1].isoformat(),
        last_price=float(candles["close"].iloc[-1]),
        total_return=float(np.expm1(rets.sum())),
        realized_vol_annual=realized_volatility(rets, PERIODS_PER_YEAR[resolution]),
        hist_var=historical_var(rets, alpha),
        hist_cvar=historical_cvar(rets, alpha),
        confidence=1 - alpha,
        garch=g.summary() if g else None,
        warnings=notes,
    )
    return report, g
