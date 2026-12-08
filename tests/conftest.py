"""Shared fixtures: a fake Horizon that serves deterministic trade aggregations."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import numpy as np
import pytest

DAY_MS = 86_400_000


def make_records(n: int = 400, seed: int = 7, start_ms: int = 1_700_000_000_000 // DAY_MS * DAY_MS,
                 gaps: tuple[int, ...] = ()) -> list[dict]:
    """Simulate a GARCH(1,1) price path and format it like Horizon trade_aggregations records."""
    rng = np.random.default_rng(seed)
    omega, a, b = 2e-5, 0.1, 0.85
    var = omega / (1 - a - b)
    price, eps = 0.12, 0.0
    recs = []
    for i in range(n):
        var = omega + a * eps**2 + b * var
        eps = np.sqrt(var) * rng.standard_t(6) / np.sqrt(6 / 4)
        open_ = price
        price = price * np.exp(eps)
        if i in gaps:
            continue
        hi, lo = max(open_, price) * 1.01, min(open_, price) * 0.99
        recs.append({
            "timestamp": str(start_ms + i * DAY_MS),
            "trade_count": str(int(rng.integers(50, 500))),
            "base_volume": f"{rng.uniform(1e5, 1e6):.7f}",
            "counter_volume": f"{rng.uniform(1e4, 1e5):.7f}",
            "avg": f"{(open_ + price) / 2:.7f}",
            "high": f"{hi:.7f}",
            "low": f"{lo:.7f}",
            "open": f"{open_:.7f}",
            "close": f"{price:.7f}",
        })
    return recs


class FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def json(self) -> dict:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeHorizon:
    """Mimics Horizon paging: 200 records per page plus a `next` link using a cursor."""

    def __init__(self, records: list[dict]):
        self.records = records
        self.calls: list[tuple[str, dict | None]] = []

    def get(self, url, params=None, timeout=30):
        self.calls.append((url, params))
        if params is None:  # following a `next` link
            q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        else:
            q = {k: str(v) for k, v in params.items()}
        offset = int(q.get("cursor", 0))
        limit = int(q.get("limit", 200))
        page = self.records[offset: offset + limit]
        nxt = f"https://fake-horizon/trade_aggregations?cursor={offset + limit}&limit={limit}"
        return FakeResponse({"_links": {"next": {"href": nxt}}, "_embedded": {"records": page}})


@pytest.fixture
def records():
    return make_records()


@pytest.fixture
def fake_horizon(records):
    return FakeHorizon(records)
