import numpy as np
import pandas as pd
import pytest
from conftest import FakeHorizon, make_records

from stellar_risk.assets import parse_asset
from stellar_risk.fetch import fetch_candles
from stellar_risk.metrics import (
    analyze,
    coverage,
    fit_garch,
    historical_cvar,
    historical_var,
    log_returns,
    realized_volatility,
)

XLM = parse_asset("XLM")
USDC = parse_asset("USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN")


def candles_from(records):
    return fetch_candles(XLM, USDC, days=1000, session=FakeHorizon(records), horizon_url="https://x")


def test_log_returns():
    r = log_returns(pd.Series([1.0, np.e, 1.0]))
    assert np.allclose(r.values, [1.0, -1.0])


def test_var_cvar_known_values():
    r = pd.Series(np.linspace(-0.10, 0.09, 20))  # step 0.01
    var = historical_var(r, 0.05)
    cvar = historical_cvar(r, 0.05)
    assert var == pytest.approx(0.0905, abs=1e-4)
    assert cvar >= var  # expected shortfall is at least VaR


def test_realized_vol_annualization():
    r = pd.Series([0.01, -0.01] * 50)
    assert realized_volatility(r, 365) == pytest.approx(r.std() * np.sqrt(365))


def test_coverage_with_gaps():
    df = candles_from(make_records(n=100, gaps=tuple(range(10, 30))))
    assert coverage(df, 86_400_000) == pytest.approx(0.8, abs=0.01)


def test_garch_recovers_reasonable_params():
    df = candles_from(make_records(n=1000, seed=1))
    g = fit_garch(log_returns(df["close"]))
    assert 0 < g.alpha < 0.4
    assert 0.5 < g.beta < 1
    assert g.persistence < 1
    assert g.nu is not None and g.nu > 2
    assert g.parametric_cvar > g.parametric_var > 0
    assert len(g.conditional_vol) == len(df) - 1


def test_garch_normal_dist():
    df = candles_from(make_records(n=500))
    g = fit_garch(log_returns(df["close"]), dist="normal")
    assert g.nu is None
    assert g.parametric_cvar > g.parametric_var > 0


def test_garch_needs_data():
    with pytest.raises(ValueError):
        fit_garch(pd.Series(np.random.default_rng(0).normal(size=10)))


def test_analyze_report(records):
    report, g = analyze(candles_from(records), pair="XLM/USDC")
    d = report.to_dict()
    assert d["n_candles"] == 400
    assert d["confidence"] == pytest.approx(0.95)
    assert d["garch"]["next_vol"] > 0
    assert d["warnings"] == []
    assert g is not None


def test_analyze_warns_on_illiquid_pair():
    df = candles_from(make_records(n=200, gaps=tuple(range(0, 200, 2))))
    report, _ = analyze(df, pair="X/Y", garch=False)
    assert any("coverage" in w or "had trades" in w for w in report.warnings)


def test_analyze_empty():
    with pytest.raises(ValueError):
        analyze(candles_from([]), pair="X/Y")
