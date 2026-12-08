# Roadmap

Planned work, grouped by complexity. Each item is (or will be) a GitHub issue.

## Trivial
- Add --quiet flag and ISO-8601 date validation for --end
- Show human-readable asset names for well-known issuers
- Add Sharpe ratio, max drawdown and skew/kurtosis to the report
- Docs: methodology page with worked example

## Medium
- Add EGARCH and GJR-GARCH model options with AIC/BIC comparison
- VaR backtesting: Kupiec POF and Christoffersen independence tests
- Multi-asset mode: correlation matrix across several pairs
- Local cache for Horizon responses
- Rolling-window volatility and VaR time series output

## High
- Soroban AMM pool data source (e.g. Soroswap / Aquarius / Phoenix)
- REST API service (FastAPI) with OpenAPI docs and Dockerfile
- Streamlit dashboard: pick a pair, see risk live
