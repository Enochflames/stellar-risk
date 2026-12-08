"""Local web dashboard for stellar-risk."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, render_template, request

from .assets import parse_asset
from .fetch import fetch_candles
from .metrics import analyze

app = Flask(__name__, template_folder=str(Path(__file__).with_name("templates")))

USDC = "USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN"


@app.get("/")
def index():
    return render_template("dashboard.html", default_counter=USDC)


@app.post("/api/analyze")
def analyze_pair():
    body = request.get_json(silent=True) or {}
    base_text = str(body.get("base", "XLM")).strip()
    counter_text = str(body.get("counter", USDC)).strip()
    days = int(body.get("days", 90))
    resolution = str(body.get("resolution", "1d"))

    try:
        days = int(body.get("days", 90))
        confidence = float(body.get("confidence", 0.95))
        if not 0.5 < confidence < 1:
            return jsonify(error="Confidence must be between 0.5 and 1."), 400
        if days <= 0:
            return jsonify(error="Days must be positive."), 400

        base = parse_asset(base_text)
        counter = parse_asset(counter_text)
        candles = fetch_candles(
            base,
            counter,
            days=days,
            resolution=resolution,
            network="public",
        )
        pair = f"{base}/{counter}"
        report, garch = analyze(
            candles,
            pair=pair,
            resolution=resolution,
            alpha=1 - confidence,
        )
    except (ValueError, RuntimeError) as exc:
        return jsonify(error=str(exc)), 400

    candle_rows = [
        {"timestamp": timestamp.isoformat(), "close": float(row["close"])}
        for timestamp, row in candles.iterrows()
    ]

    return jsonify(
        report=report.to_dict(),
        candles=candle_rows,
        conditional_vol=(
            [
                {"timestamp": timestamp.isoformat(), "value": float(value)}
                for timestamp, value in garch.conditional_vol.items()
            ]
            if garch
            else []
        ),
    )


def main():
    app.run(host="127.0.0.1", port=8000, debug=True)


if __name__ == "__main__":
    main()
