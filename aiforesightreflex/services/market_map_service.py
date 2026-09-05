"""Deterministic summaries for AI Factory value-chain coverage."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from .market_service import get_segment_weights


def summarize_market_map(
    companies: list[dict[str, Any]],
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Summarize segment coverage and weighted exposure from company records."""

    weights = weights or get_segment_weights()
    coverage = {segment: 0 for segment in weights}
    exposure = defaultdict(float)
    company_count = defaultdict(int)

    for company in companies:
        roles = [company.get("primary_infrastructure_role", company.get("role", ""))]
        secondary = company.get("secondary_infrastructure_roles", [])
        if isinstance(secondary, str):
            secondary = [part.strip() for part in secondary.split("|") if part.strip()]
        roles.extend(secondary)
        for role in set(roles):
            if role in coverage:
                coverage[role] += 1
                company_count[role] += 1
                exposure[role] += float(company.get("ai_factory_exposure", 0.0) or 0.0)

    weighted_exposure = {
        segment: round((exposure[segment] / company_count[segment] if company_count[segment] else 0.0) * weights[segment], 2)
        for segment in weights
    }
    gaps = [segment for segment in weights if coverage[segment] == 0]
    return {
        "segment_count": len(weights),
        "coverage": coverage,
        "weighted_exposure": weighted_exposure,
        "total_weighted_exposure": round(sum(weighted_exposure.values()), 2),
        "supply_chain_gaps": gaps,
    }
