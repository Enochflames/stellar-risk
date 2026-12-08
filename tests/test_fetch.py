from datetime import datetime, timezone

import pytest

from stellar_risk.assets import parse_asset
from stellar_risk.fetch import fetch_candles

XLM = parse_asset("XLM")
USDC = parse_asset("USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN")


def test_paginates_all_records(fake_horizon, records):
    df = fetch_candles(XLM, USDC, days=400, session=fake_horizon, horizon_url="https://fake-horizon")
    assert len(df) == len(records) == 400
    # two full pages of 200, then an empty page that ends pagination
    assert len(fake_horizon.calls) == 3
    assert fake_horizon.calls[1][1] is None  # later pages follow the `next` link as-is
    assert df.index.is_monotonic_increasing
    assert str(df.index.tz) == "UTC"
    assert list(df.columns)[:4] == ["open", "high", "low", "close"]


def test_first_request_params(fake_horizon):
    end = datetime(2026, 12, 1, tzinfo=timezone.utc)
    fetch_candles(XLM, USDC, days=30, session=fake_horizon, horizon_url="https://fake-horizon", end=end)
    url, params = fake_horizon.calls[0]
    assert url == "https://fake-horizon/trade_aggregations"
    assert params["base_asset_type"] == "native"
    assert params["counter_asset_code"] == "USDC"
    assert params["resolution"] == 86_400_000
    assert params["start_time"] % 86_400_000 == 0 and params["end_time"] % 86_400_000 == 0
    assert params["end_time"] - params["start_time"] == 30 * 86_400_000
    assert params["limit"] == 200


def test_empty_response():
    from conftest import FakeHorizon

    df = fetch_candles(XLM, USDC, session=FakeHorizon([]), horizon_url="https://fake-horizon")
    assert df.empty


def test_bad_resolution(fake_horizon):
    with pytest.raises(ValueError):
        fetch_candles(XLM, USDC, resolution="2h", session=fake_horizon)
