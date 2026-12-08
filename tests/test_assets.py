import pytest

from stellar_risk.assets import parse_asset

USDC = "USDC:GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN"


@pytest.mark.parametrize("text", ["XLM", "xlm", "native", " XLM "])
def test_native(text):
    a = parse_asset(text)
    assert a.is_native
    assert a.to_params("base") == {"base_asset_type": "native"}


def test_alphanum4():
    a = parse_asset(USDC)
    assert a.asset_type == "credit_alphanum4"
    p = a.to_params("counter")
    assert p["counter_asset_code"] == "USDC"
    assert p["counter_asset_issuer"].startswith("GA5Z")


def test_alphanum12():
    a = parse_asset("LONGASSET123:" + USDC.split(":")[1])
    assert a.asset_type == "credit_alphanum12"


@pytest.mark.parametrize("bad", ["USDC", "USDC:notakey", "TOO_LONG_CODE_X:" + USDC.split(":")[1], ":GABC"])
def test_invalid(bad):
    with pytest.raises(ValueError):
        parse_asset(bad)
