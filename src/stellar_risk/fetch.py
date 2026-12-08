"""Fetch OHLC candles from Horizon's ``/trade_aggregations`` endpoint."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

import pandas as pd

from .assets import Asset

HORIZON_URLS = {
    "public": "https://horizon.stellar.org",
    "testnet": "https://horizon-testnet.stellar.org",
}

# Resolutions Horizon accepts (milliseconds).
RESOLUTIONS = {
    "1m": 60_000,
    "5m": 300_000,
    "15m": 900_000,
    "1h": 3_600_000,
    "1d": 86_400_000,
    "1w": 604_800_000,
}

PAGE_LIMIT = 200  # hard cap enforced by Horizon


class _Session(Protocol):
    def get(self, url: str, params: dict | None = ..., timeout: float = ...) -> Any: ...


def _default_session() -> _Session:
    import requests

    s = requests.Session()
    s.headers["User-Agent"] = "stellar-risk (+https://github.com/)"
    return s


def _get_json(session: _Session, url: str, params: dict | None, retries: int = 3) -> dict:
    for attempt in range(retries):
        resp = session.get(url, params=params, timeout=30)
        status = getattr(resp, "status_code", 200)
        if status == 429 and attempt < retries - 1:  # rate limited
            time.sleep(2**attempt)
            continue
        if hasattr(resp, "raise_for_status"):
            resp.raise_for_status()
        return resp.json()
    raise RuntimeError("Horizon rate limit: retries exhausted")


def fetch_candles(
    base: Asset,
    counter: Asset,
    *,
    days: int = 90,
    resolution: str = "1d",
    network: str = "public",
    horizon_url: str | None = None,
    end: datetime | None = None,
    session: _Session | None = None,
    max_pages: int = 100,
) -> pd.DataFrame:
    """Return a DataFrame of OHLCV candles indexed by UTC timestamp.

    Prices are quoted as *counter per base* (e.g. USDC per XLM).
    Periods with no trades are absent from Horizon's response, so the index
    may have gaps; see :func:`stellar_risk.metrics.coverage`.
    """
    if resolution not in RESOLUTIONS:
        raise ValueError(f"resolution must be one of {sorted(RESOLUTIONS)}")
    if days <= 0:
        raise ValueError("days must be positive")

    base_url = horizon_url or HORIZON_URLS[network]
    session = session or _default_session()
    res_ms = RESOLUTIONS[resolution]

    end = end or datetime.now(timezone.utc)
    end_ms = int(end.timestamp() * 1000) // res_ms * res_ms  # Horizon wants aligned bounds
    start_ms = int((end - timedelta(days=days)).timestamp() * 1000) // res_ms * res_ms

    params: dict | None = {
        **base.to_params("base"),
        **counter.to_params("counter"),
        "resolution": res_ms,
        "start_time": start_ms,
        "end_time": end_ms,
        "limit": PAGE_LIMIT,
        "order": "asc",
    }
    url = f"{base_url}/trade_aggregations"

    records: list[dict] = []
    for _ in range(max_pages):
        payload = _get_json(session, url, params)
        page = payload.get("_embedded", {}).get("records", [])
        records.extend(page)
        nxt = payload.get("_links", {}).get("next", {}).get("href")
        if len(page) < PAGE_LIMIT or not nxt:
            break
        url, params = nxt, None  # next href already carries the query string

    return _records_to_frame(records)


def _records_to_frame(records: list[dict]) -> pd.DataFrame:
    cols = ["open", "high", "low", "close", "base_volume", "counter_volume", "trade_count"]
    if not records:
        return pd.DataFrame(columns=cols, index=pd.DatetimeIndex([], tz="UTC", name="timestamp"))
    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"].astype("int64"), unit="ms", utc=True)
    df = df.set_index("timestamp").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[cols].astype(float)
