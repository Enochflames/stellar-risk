"""Human-readable output and charts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .metrics import GarchResult, RiskReport


def format_text(r: RiskReport) -> str:
    pct = lambda x: f"{x * 100:.2f}%"
    conf = f"{r.confidence:.0%}"
    lines = [
        f"stellar-risk · {r.pair} · {r.resolution} candles",
        f"Window        {r.start[:10]} → {r.end[:10]}  ({r.n_candles} candles, {r.coverage:.0%} coverage)",
        f"Last price    {r.last_price:.7g}",
        f"Total return  {pct(r.total_return)}",
        f"Realized vol  {pct(r.realized_vol_annual)} annualized",
        f"Hist VaR {conf}  {pct(r.hist_var)} per period",
        f"Hist CVaR {conf} {pct(r.hist_cvar)} per period",
    ]
    if r.garch:
        g = r.garch
        dist = f"t(ν={g['nu']:.1f})" if g["nu"] else "normal"
        lines += [
            f"GARCH(1,1)    α={g['alpha']:.3f} β={g['beta']:.3f} persistence={g['persistence']:.3f} [{dist}]",
            f"Next-period σ {pct(g['next_vol'])}",
            f"GARCH VaR {conf}  {pct(g['parametric_var'])}",
            f"GARCH CVaR {conf} {pct(g['parametric_cvar'])}",
        ]
    for w in r.warnings:
        lines.append(f"⚠ {w}")
    return "\n".join(lines)


def plot(candles: pd.DataFrame, garch: GarchResult | None, path: str | Path, title: str) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path = Path(path)
    rows = 2 if garch is not None else 1
    fig, axes = plt.subplots(rows, 1, figsize=(10, 3.2 * rows), sharex=True, squeeze=False)
    ax = axes[0, 0]
    ax.plot(candles.index, candles["close"], color="#1f4e79", lw=1.4)
    ax.set_ylabel("Close")
    ax.set_title(title, loc="left", fontsize=11)
    ax.grid(alpha=0.25)
    if garch is not None:
        ax2 = axes[1, 0]
        ax2.plot(garch.conditional_vol.index, garch.conditional_vol * 100, color="#c0504d", lw=1.2)
        ax2.set_ylabel("GARCH σ (%)")
        ax2.grid(alpha=0.25)
    for a in axes[:, 0]:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
