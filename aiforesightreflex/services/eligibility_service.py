"""Validation rules for public-company research candidates."""

from __future__ import annotations

import re
from typing import Any


SUPPORTED_EXCHANGES = {
    "NASDAQ", "NMS", "NGM", "NCM", "NMA",
    "NYSE", "NYQ", "NYSEARCA", "NYSEMKT", "AMEX", "ASE",
    "TSX", "TOR", "LSE", "HKEX", "TSE", "ASX", "NSE", "BSE",
    "SIX", "XETRA", "EURONEXT",
}
SUPPORTED_COUNTRIES = {
    "US", "UNITED STATES", "CANADA", "UNITED KINGDOM", "UK", "JAPAN",
    "CHINA", "AUSTRALIA", "INDIA", "SWITZERLAND", "GERMANY", "FRANCE",
    "NETHERLANDS", "IRELAND", "SINGAPORE", "TAIWAN",
}


def validate_public_company(candidate: dict[str, Any]) -> tuple[bool, str]:
    """Return eligibility and a human-readable reason for an issuer candidate."""

    ticker = str(candidate.get("ticker", candidate.get("symbol", ""))).strip().upper()
    exchange = str(candidate.get("exchange", "")).strip().upper()
    country = str(candidate.get("country", "")).strip().upper()
    listed = candidate.get("is_publicly_listed", True)

    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.\-]{0,9}", ticker):
        return False, "Ticker is missing or malformed."
    if not listed:
        return False, "Issuer is not publicly listed."
    if exchange not in SUPPORTED_EXCHANGES:
        return False, f"Unsupported or unknown exchange: {exchange or 'missing'}."
    if country not in SUPPORTED_COUNTRIES:
        return False, f"Unsupported or unknown country: {country or 'missing'}."
    return True, "Public listing, exchange, country, and ticker validated."
