"""Seed issues for the Drips Stellar Wave.

Usage (requires the GitHub CLI, logged in, run from the repo root):
    python scripts/issues.py --create         # opens every issue on GitHub
    python scripts/issues.py --roadmap        # regenerates docs/ROADMAP.md
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

FOOTER = """
## Acceptance criteria (all issues)
- [ ] Tests added that run offline (use the `FakeHorizon` fixture in `tests/conftest.py`)
- [ ] `pytest` and `ruff check .` pass
- [ ] README/docs updated if the change is user-facing

Apply through the **Drips Wave app**. Please wait to be assigned before starting.
"""

ISSUES = [
    # ---------------- Trivial ----------------
    {
        "title": "Add --quiet flag and ISO-8601 date validation for --end",
        "complexity": "trivial",
        "labels": ["area:cli", "good first issue"],
        "body": """## Background
Scripts that call `stellar-risk` want only the JSON, and users want to analyse a historical window rather than one ending now.

## What to build
- `--end YYYY-MM-DD` CLI option, passed through to `fetch_candles(end=...)` as a UTC datetime
- A clear error (exit code 2) for invalid dates and for an end date in the future
- `--quiet` suppresses everything except `--json` output and errors

## Key files
`src/stellar_risk/cli.py`, `tests/test_cli.py`""",
    },
    {
        "title": "Show human-readable asset names for well-known issuers",
        "complexity": "trivial",
        "labels": ["area:ux", "good first issue"],
        "body": """## Background
`USDC:GA5Z…KZVN` is hard to read. Common assets should show as e.g. `USDC (Circle)`.

## What to build
- `src/stellar_risk/known_assets.py` with a small dict of issuer → label for public-network assets (USDC, EURC, AQUA, yXLM...), each with a source link in a comment
- Use it in `Asset.__str__`, falling back to the current short form

## Key files
`src/stellar_risk/assets.py`, new `known_assets.py`, `tests/test_assets.py`""",
    },
    {
        "title": "Add Sharpe ratio, max drawdown and skew/kurtosis to the report",
        "complexity": "trivial",
        "labels": ["area:metrics", "good first issue"],
        "body": """## What to build
Pure functions in `metrics.py`:
- `max_drawdown(prices)`: largest peak-to-trough fall, as a positive fraction
- `sharpe_ratio(returns, periods_per_year, rf=0.0)`: annualized
- `skewness` and `excess_kurtosis` of returns
Add them to `RiskReport`, the text output and the JSON.

## Acceptance
Unit tests with hand-computed expected values for small series.

## Key files
`src/stellar_risk/metrics.py`, `src/stellar_risk/report.py`, `tests/test_metrics.py`""",
    },
    {
        "title": "Docs: methodology page with worked example",
        "complexity": "trivial",
        "labels": ["area:docs"],
        "body": """## What to build
`docs/METHODOLOGY.md` explains each metric step by step: the formula, the intuition, and a worked numeric example on a 10-row toy series. Include the GARCH VaR/ES formulas for Student-t and normal errors, and link it from the README.""",
    },
    # ---------------- Medium ----------------
    {
        "title": "Add EGARCH and GJR-GARCH model options with AIC/BIC comparison",
        "complexity": "medium",
        "labels": ["area:metrics", "statistics"],
        "body": """## Background
Crypto volatility often reacts more to drops than to rises (the leverage effect). GARCH(1,1) is symmetric.

## What to build
- `fit_garch(..., model="garch"|"egarch"|"gjr")`
- CLI `--model` flag, plus `--model auto`, which fits all three and picks the lowest BIC
- Report the chosen model and its information criteria

## Key files
`src/stellar_risk/metrics.py`, `src/stellar_risk/cli.py`, tests""",
    },
    {
        "title": "VaR backtesting: Kupiec POF and Christoffersen independence tests",
        "complexity": "medium",
        "labels": ["area:metrics", "statistics"],
        "body": """## Background
A VaR model is only useful if it is calibrated. We need to show how often real losses exceeded the forecast.

## What to build
- `src/stellar_risk/backtest.py`: rolling one-step GARCH VaR over a window (refit every k periods, configurable)
- Count exceedances; Kupiec proportion-of-failures LR test; Christoffersen conditional coverage test
- A `stellar-risk backtest ...` subcommand that prints the exceedance rate and p-values

## Acceptance
Tests check the LR statistics against hand-calculated values for a known exceedance sequence.""",
    },
    {
        "title": "Multi-asset mode: correlation matrix across several pairs",
        "complexity": "medium",
        "labels": ["area:metrics", "area:cli"],
        "body": """## What to build
- `stellar-risk portfolio XLM/USDC:G... AQUA:G.../XLM ...` fetches each pair and aligns the returns on common timestamps
- Outputs a correlation matrix, an equal-weight portfolio VaR (historical), and an optional heatmap PNG
- Handles pairs with different coverage (inner join, plus a warning)

## Key files
New `src/stellar_risk/portfolio.py`, `cli.py` subcommands, tests""",
    },
    {
        "title": "Local cache for Horizon responses",
        "complexity": "medium",
        "labels": ["area:fetch", "performance"],
        "body": """## Background
Repeated runs re-download the same history and add load to Horizon.

## What to build
- Cache completed (past) candles on disk (`~/.cache/stellar-risk/`, parquet or sqlite), keyed by pair + resolution + network
- Only fetch missing ranges, and never cache the still-open current candle
- `--no-cache` and `--clear-cache` flags

## Acceptance
Tests verify the second call makes fewer requests, using `FakeHorizon.calls`.""",
    },
    {
        "title": "Rolling-window volatility and VaR time series output",
        "complexity": "medium",
        "labels": ["area:metrics"],
        "body": """## What to build
- `rolling_risk(returns, window=30)` returns a DataFrame of rolling realized vol, historical VaR and CVaR
- CLI `--rolling 30` adds those lines to the chart and saves them to CSV
- Document how to interpret the result for regime changes""",
    },
    # ---------------- High ----------------
    {
        "title": "Soroban AMM pool data source (e.g. Soroswap / Aquarius / Phoenix)",
        "complexity": "high",
        "labels": ["area:fetch", "soroban"],
        "body": """## Background
A large share of Stellar liquidity now sits in Soroban AMMs, not the classic SDEX orderbook, and those trades don't show up in `/trade_aggregations`.

## What to build
- A pluggable data-source interface (`DataSource.fetch_candles(...)`), with Horizon as the first implementation
- A second implementation that builds candles from swap events of at least one Soroban AMM, via Stellar RPC `getEvents` or a public indexer API
- `--source horizon|<amm>` CLI flag
- Docs on how prices are derived from swap amounts

## Acceptance
Offline tests with recorded event fixtures. The PR description must cite the AMM contract and event schema used.""",
    },
    {
        "title": "REST API service (FastAPI) with OpenAPI docs and Dockerfile",
        "complexity": "high",
        "labels": ["area:api"],
        "body": """## Background
Wallets and dApps that aren't written in Python need an HTTP endpoint.

## What to build
- `stellar_risk/api.py` (FastAPI): `GET /risk?base=XLM&counter=USDC:G...&days=90&resolution=1d&confidence=0.95` returns the JSON report
- In-memory TTL cache, input validation, clear 4xx errors
- A Dockerfile and a README section on deployment; FastAPI/uvicorn as an optional `[api]` extra

## Acceptance
Tests using FastAPI's TestClient with `FakeHorizon`.""",
    },
    {
        "title": "Streamlit dashboard: pick a pair, see risk live",
        "complexity": "high",
        "labels": ["area:ui"],
        "body": """## What to build
`app/dashboard.py` (Streamlit), installable via an `[app]` extra:
- Asset pickers (known assets plus a custom CODE:ISSUER), window, resolution and confidence controls
- Price chart, GARCH σ chart, metric cards, a VaR backtest panel (once the VaR backtesting issue has landed) and CSV download
- Deploy instructions for Streamlit Community Cloud""",
    },
]

POINTS_LABEL = {"trivial": "complexity:trivial", "medium": "complexity:medium", "high": "complexity:high"}


def create() -> None:
    for issue in ISSUES:
        # The "Stellar Wave" label is added later from the Drips dashboard, once the repo is approved.
        labels = [POINTS_LABEL[issue["complexity"]], *issue["labels"]]
        for label in labels:  # create labels if missing (ignore "already exists")
            subprocess.run(["gh", "label", "create", label, "--force"], capture_output=True, check=False)
        cmd = ["gh", "issue", "create", "--title", issue["title"], "--body", issue["body"] + "\n" + FOOTER]
        for label in labels:
            cmd += ["--label", label]
        subprocess.run(cmd, check=True)


def roadmap() -> None:
    lines = ["# Roadmap", "", "Planned work, grouped by complexity. Each item is (or will be) a GitHub issue.", ""]
    for level in ("trivial", "medium", "high"):
        lines.append(f"## {level.title()}")
        lines += [f"- {i['title']}" for i in ISSUES if i["complexity"] == level]
        lines.append("")
    Path(__file__).resolve().parents[1].joinpath("docs/ROADMAP.md").write_text("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--create", action="store_true")
    ap.add_argument("--roadmap", action="store_true")
    a = ap.parse_args()
    if a.roadmap:
        roadmap()
    if a.create:
        create()
    if not (a.create or a.roadmap):
        ap.print_help()
