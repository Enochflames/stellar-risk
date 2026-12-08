# stellar-risk

**Volatility and Value-at-Risk analytics for any Stellar DEX trading pair.**

`stellar-risk` pulls OHLC candles straight from Horizon's public `/trade_aggregations` endpoint and turns them into the risk numbers traders, wallets, treasuries and protocol teams actually need: realized volatility, GARCH(1,1) conditional volatility forecasts, and Value-at-Risk / Expected Shortfall. No API keys, no indexer, no database.

[![CI](https://github.com/OWNER/stellar-risk/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/stellar-risk/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Stellar Wave](https://img.shields.io/badge/Drips-Stellar%20Wave-7d73b2)

---

## Why

Stellar has explorers, price feeds and routing, but no open, reproducible way to answer *"how risky is this asset?"*:

- **Wallets & dApps** want to warn users before they swap into a volatile or illiquid asset.
- **Anchors and treasuries** holding XLM or issued assets need a daily VaR figure.
- **Lending / AMM protocols on Soroban** need volatility inputs for collateral factors and fee tiers.
- **Asset issuers** want to show how stable their token's market actually is.

`stellar-risk` gives all of them the same transparent, peer-reviewable methodology in one `pip install`.

## Features

- 🔌 **Any pair on the SDEX**: `XLM`, or any `CODE:ISSUER` (alphanum4 and alphanum12), public network or testnet
- 📄 **Full pagination** over Horizon's 200-record cap, with retry on rate limits
- 📈 **Metrics**: log returns, annualized realized volatility, historical VaR & CVaR
- 🌊 **GARCH(1,1)** with Student-t or normal errors, a one-step-ahead σ forecast, and parametric VaR/CVaR from that forecast
- 🧭 **Liquidity awareness**: reports how many periods actually traded and warns when gaps make risk look smaller than it is
- 🖥 **CLI + Python API**, with text, JSON, CSV and PNG chart outputs

## Install

```bash
pip install git+https://github.com/OWNER/stellar-risk.git
# or, for development
git clone https://github.com/OWNER/stellar-risk.git && cd stellar-risk
pip install -e ".[dev]"
```

## Quick start (CLI)

```bash
# XLM priced in Circle's USDC, last 180 days, daily candles
stellar-risk XLM USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN --days 180 --plot xlm_usdc.png
```

The output looks like this (the numbers here are illustrative):

```
stellar-risk · XLM/USDC:GA5Z…KZVN · 1d candles
Window        2026-06-11 → 2026-12-07  (180 candles, 100% coverage)
Last price    0.1475336
Total return  18.08%
Realized vol  36.90% annualized
Hist VaR 95%  3.20% per period
Hist CVaR 95% 4.51% per period
GARCH(1,1)    α=0.046 β=0.929 persistence=0.975 [t(ν=7.3)]
Next-period σ 2.55%
GARCH VaR 95%  3.98%
GARCH CVaR 95% 5.46%
```

Useful flags:

| Flag | Default | Meaning |
|---|---|---|
| `--days N` | 90 | Look-back window |
| `--resolution` | `1d` | `1m 5m 15m 1h 1d 1w` |
| `--confidence` | 0.95 | VaR / CVaR confidence level |
| `--dist` | `t` | GARCH error distribution (`t` or `normal`) |
| `--network` | `public` | `public` or `testnet` |
| `--horizon-url` | – | Use your own Horizon instance |
| `--json` | – | Machine-readable report |
| `--plot FILE.png` | – | Price + conditional volatility chart |
| `--csv FILE.csv` | – | Save the raw candles |
| `--no-garch` | – | Historical metrics only |

## Python API

```python
from stellar_risk import parse_asset, fetch_candles, analyze

xlm = parse_asset("XLM")
usdc = parse_asset("USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN")

candles = fetch_candles(xlm, usdc, days=365, resolution="1d")   # pandas DataFrame
report, garch = analyze(candles, pair="XLM/USDC", alpha=0.01)  # 99% VaR

print(report.realized_vol_annual, report.hist_var, report.garch["parametric_var"])
garch.conditional_vol.plot()
```

## Methodology

| Metric | Definition |
|---|---|
| Returns | `r_t = ln(P_t / P_{t-1})` on candle close prices (counter per base) |
| Realized vol | `std(r) · √N`, with N = periods per year (365 for daily, since the DEX trades every day) |
| Historical VaR(α) | `−quantile(r, α)`, reported as a positive loss fraction per period |
| Historical CVaR(α) | `−mean(r | r ≤ quantile(r, α))` |
| GARCH(1,1) | `σ²_t = ω + α·ε²_{t−1} + β·σ²_{t−1}`, constant mean, fitted by MLE with [`arch`](https://github.com/bashtage/arch) |
| GARCH VaR / CVaR | One-step-ahead `μ + q_α·σ_{t+1}`, with closed-form Expected Shortfall for the standardized t or normal distribution |

**Caveats.** Horizon leaves out periods with no trades. For thin pairs, returns then span several periods, so volatility per period is overstated while the number of observations shrinks. `stellar-risk` reports `coverage` and warns below 80%. This tool measures market risk only; it is not financial advice.

## Project layout

```
src/stellar_risk/
  assets.py    # XLM / CODE:ISSUER parsing → Horizon params
  fetch.py     # paginated /trade_aggregations client
  metrics.py   # returns, vol, VaR/CVaR, GARCH, analyze()
  report.py    # text formatter + matplotlib chart
  cli.py       # `stellar-risk` command
tests/         # offline tests against a fake Horizon (no network needed)
```

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md) and the [open issues](../../issues). Highlights:
Soroban AMM pool data, EGARCH/GJR models, VaR backtesting (Kupiec/Christoffersen), multi-asset correlation, a REST API, and a web dashboard.

## Contributing

Contributions are welcome, and this repo takes part in the **Drips Stellar Wave** program: issues labelled `Stellar Wave` earn points during each Wave. Read [CONTRIBUTING.md](CONTRIBUTING.md) before you start.

## License

MIT © Adebayo Obaloluwa Enoch
