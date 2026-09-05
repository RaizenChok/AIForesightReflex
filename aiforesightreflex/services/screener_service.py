"""External public-company discovery with a deterministic local fallback."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from ..universe import AI_FACTORY_CANDIDATE_UNIVERSE


class PublicCompanyProvider(Protocol):
    """Source of normalized public-company candidates."""

    def discover(self, query: str, limit: int) -> list[dict[str, Any]]: ...


@dataclass
class JsonPublicCompanyProvider:
    """Paginated JSON provider with bounded retries for transient failures."""

    endpoint: str
    timeout: float = 120.0
    retries: int = 2
    page_size: int = 100

    def discover(self, query: str, limit: int) -> list[dict[str, Any]]:
        raw_items: list[Any] = []
        page = 1
        while len(raw_items) < limit:
            page_limit = min(self.page_size, limit - len(raw_items))
            response = None
            last_error: Exception | None = None
            for attempt in range(self.retries + 1):
                try:
                    response = httpx.get(
                        self.endpoint,
                        params={"query": query, "limit": page_limit, "page": page},
                        timeout=self.timeout,
                    )
                    response.raise_for_status()
                    break
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_error = exc
                    if attempt == self.retries:
                        raise
            if response is None:
                raise last_error or RuntimeError("Public-company provider failed")
            payload = response.json()
            items = payload.get("companies", []) if isinstance(payload, dict) else payload
            if not isinstance(items, list) or not items:
                break
            raw_items.extend(items)
            if len(items) < page_limit:
                break
            page += 1
        return [item for item in raw_items if isinstance(item, dict)]


def _normalize_candidate(item: dict[str, Any]) -> dict[str, Any] | None:
    ticker = str(item.get("ticker", item.get("symbol", ""))).strip().upper()
    if not ticker:
        return None
    return {
        "ticker": ticker,
        "company_name": str(item.get("company_name", item.get("name", ticker))),
        "exchange": str(item.get("exchange", "")),
        "country": str(item.get("country", "")),
        "is_publicly_listed": bool(item.get("is_publicly_listed", True)),
    }


def discover_public_companies(
    query: str = "AI infrastructure",
    limit: int = 100,
    timeout: float | None = None,
    provider: PublicCompanyProvider | None = None,
) -> list[dict[str, Any]]:
    """Discover public companies from a configured JSON screener endpoint.

    The endpoint may return either a list or ``{"companies": [...]}``.
    Without configuration, the curated seed universe remains an offline fallback.
    """

    endpoint = os.getenv("PUBLIC_COMPANY_SCREENER_URL", "").strip()
    if provider is None and endpoint:
        provider = JsonPublicCompanyProvider(
            endpoint=endpoint,
            timeout=timeout or float(os.getenv("RESEARCH_REQUEST_TIMEOUT_SECONDS", "120")),
        )
    raw_items = provider.discover(query, limit) if provider else AI_FACTORY_CANDIDATE_UNIVERSE

    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        candidate = _normalize_candidate(item)
        if candidate is None or candidate["ticker"] in seen:
            continue
        if not candidate["is_publicly_listed"]:
            continue
        seen.add(candidate["ticker"])
        results.append(candidate)
        if len(results) >= limit:
            break
    return results
