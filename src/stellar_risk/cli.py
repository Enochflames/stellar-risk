"""Command-line interface: ``stellar-risk BASE COUNTER [options]``."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .assets import parse_asset
from .fetch import HORIZON_URLS, RESOLUTIONS, fetch_candles
from .metrics import analyze
from .report import format_text, plot


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="stellar-risk",
        description="Volatility and Value-at-Risk for any Stellar DEX trading pair.",
        epilog="Example: stellar-risk XLM USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN --days 180",
    )
    p.add_argument("base", help="Base asset: XLM or CODE:ISSUER")
    p.add_argument("counter", help="Counter asset: XLM or CODE:ISSUER (price is counter per base)")
    p.add_argument("--days", type=int, default=90, help="Look-back window in days (default 90)")
    p.add_argument("--resolution", choices=sorted(RESOLUTIONS), default="1d", help="Candle size (default 1d)")
    p.add_argument("--network", choices=sorted(HORIZON_URLS), default="public")
    p.add_argument("--horizon-url", help="Custom Horizon URL (overrides --network)")
    p.add_argument("--confidence", type=float, default=0.95, help="VaR confidence level (default 0.95)")
    p.add_argument("--dist", choices=["t", "normal"], default="t", help="GARCH error distribution")
    p.add_argument("--no-garch", action="store_true", help="Skip the GARCH fit")
    p.add_argument("--json", action="store_true", help="Print the report as JSON")
    p.add_argument("--plot", metavar="FILE.png", help="Save a price + volatility chart")
    p.add_argument("--csv", metavar="FILE.csv", help="Save the raw candles")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 0.5 < args.confidence < 1:
        print("error: --confidence must be between 0.5 and 1", file=sys.stderr)
        return 2
    try:
        base, counter = parse_asset(args.base), parse_asset(args.counter)
        candles = fetch_candles(
            base, counter,
            days=args.days, resolution=args.resolution,
            network=args.network, horizon_url=args.horizon_url,
        )
        pair = f"{base}/{counter}"
        report, garch = analyze(
            candles, pair=pair, resolution=args.resolution,
            alpha=1 - args.confidence, garch=not args.no_garch, dist=args.dist,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.csv:
        candles.to_csv(args.csv)
    if args.plot:
        plot(candles, garch, args.plot, title=f"{pair} · {args.resolution}")
    print(json.dumps(report.to_dict(), indent=2) if args.json else format_text(report))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
