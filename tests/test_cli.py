import json

import pytest
from conftest import FakeHorizon

from stellar_risk import cli

USDC = "USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN"


@pytest.fixture(autouse=True)
def offline(monkeypatch, records):
    monkeypatch.setattr("stellar_risk.fetch._default_session", lambda: FakeHorizon(records))


def test_text_output(capsys):
    assert cli.main(["XLM", USDC, "--days", "400"]) == 0
    out = capsys.readouterr().out
    assert "Realized vol" in out and "GARCH(1,1)" in out


def test_json_plot_csv(capsys, tmp_path):
    png, csv = tmp_path / "c.png", tmp_path / "c.csv"
    assert cli.main(["XLM", USDC, "--json", "--plot", str(png), "--csv", str(csv)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["n_candles"] == 400
    assert png.stat().st_size > 1000
    assert csv.read_text().startswith("timestamp")


def test_bad_asset_exit_code(capsys):
    assert cli.main(["XLM", "USDC"]) == 2
    assert "Invalid asset" in capsys.readouterr().err


def test_bad_confidence():
    assert cli.main(["XLM", USDC, "--confidence", "1.5"]) == 2
