"""Parsing Stellar asset identifiers into Horizon query parameters."""

from __future__ import annotations

import re
from dataclasses import dataclass

_CODE_RE = re.compile(r"^[A-Za-z0-9]{1,12}$")
_ISSUER_RE = re.compile(r"^G[A-Z2-7]{55}$")


@dataclass(frozen=True)
class Asset:
    """A Stellar asset: either the native lumen (XLM) or a CODE:ISSUER credit asset."""

    code: str
    issuer: str | None = None

    @property
    def is_native(self) -> bool:
        return self.issuer is None

    @property
    def asset_type(self) -> str:
        if self.is_native:
            return "native"
        return "credit_alphanum4" if len(self.code) <= 4 else "credit_alphanum12"

    def to_params(self, prefix: str) -> dict[str, str]:
        """Return Horizon query params, e.g. prefix='base' -> base_asset_type=..."""
        params = {f"{prefix}_asset_type": self.asset_type}
        if not self.is_native:
            params[f"{prefix}_asset_code"] = self.code
            params[f"{prefix}_asset_issuer"] = self.issuer  # type: ignore[assignment]
        return params

    def __str__(self) -> str:
        return "XLM" if self.is_native else f"{self.code}:{self.issuer[:4]}…{self.issuer[-4:]}"  # type: ignore[index]


def parse_asset(text: str) -> Asset:
    """Parse ``XLM`` / ``native`` or ``CODE:ISSUER`` into an :class:`Asset`.

    >>> parse_asset("XLM").is_native
    True
    """
    text = text.strip()
    if text.upper() in {"XLM", "NATIVE"}:
        return Asset(code="XLM")
    if ":" not in text:
        raise ValueError(
            f"Invalid asset '{text}'. Use 'XLM' for lumens or 'CODE:ISSUER' for issued assets."
        )
    code, issuer = text.split(":", 1)
    if not _CODE_RE.match(code):
        raise ValueError(f"Invalid asset code '{code}': must be 1-12 alphanumeric characters.")
    if not _ISSUER_RE.match(issuer):
        raise ValueError(f"Invalid issuer '{issuer}': must be a 56-character G... public key.")
    return Asset(code=code, issuer=issuer)
