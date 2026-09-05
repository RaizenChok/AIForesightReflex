# aiforesightreflex/services/evidence_service.py

from __future__ import annotations

import time
from datetime import date
from typing import Any

from .sec_service import get_sec_evidence
from .tavily_service import search_company_web_evidence


# ============================================================
# IN-MEMORY RESEARCH CACHE
# ============================================================

_EVIDENCE_CACHE: dict[
    str,
    tuple[
        float,
        list[dict[str, Any]],
    ],
] = {}


CACHE_SECONDS = 60 * 60 * 6
# 6 hours


def _cache_key(
    ticker: str,
) -> str:

    return (
        ticker.strip().upper()
    )


def _get_cached(
    ticker: str,
) -> list[dict[str, Any]] | None:

    key = _cache_key(
        ticker
    )

    cached = _EVIDENCE_CACHE.get(
        key
    )

    if cached is None:
        return None

    created_at, evidence = cached

    age = (
        time.time()
        - created_at
    )

    if age > CACHE_SECONDS:

        _EVIDENCE_CACHE.pop(
            key,
            None,
        )

        return None

    return evidence


def _save_cache(
    ticker: str,
    evidence: list[dict[str, Any]],
) -> None:

    _EVIDENCE_CACHE[
        _cache_key(ticker)
    ] = (
        time.time(),
        evidence,
    )


# ============================================================
# DEDUPLICATION
# ============================================================

def _deduplicate(
    evidence: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    unique: list[
        dict[str, Any]
    ] = []

    seen: set[str] = set()

    for item in evidence:

        url = str(
            item.get(
                "source_url",
                "",
            )
        )

        excerpt = str(
            item.get(
                "excerpt",
                "",
            )
        )

        key = (
            url
            + "|"
            + excerpt[:250]
        )

        if key in seen:
            continue

        seen.add(
            key
        )

        if not str(item.get("claim", "")).strip():
            item["claim"] = excerpt.split(".")[0].strip()
        if not str(item.get("source_date", "")).strip():
            item["source_date"] = date.today().isoformat()

        unique.append(
            item
        )

    return unique


# ============================================================
# MAIN COLLECTION
# ============================================================

def collect_company_evidence(
    ticker: str,
    company_name: str = "",
    infrastructure_role: str = "",
    force_refresh: bool = False,
) -> list[dict[str, Any]]:
    """
    Gather AIForesight evidence from:

    1. SEC EDGAR filings
    2. Tavily current web research

    Results are cached for six hours to avoid unnecessary
    API calls during repeated demonstrations.
    """

    ticker = (
        ticker.strip().upper()
    )

    if not force_refresh:

        cached = _get_cached(
            ticker
        )

        if cached is not None:
            return cached

    evidence: list[
        dict[str, Any]
    ] = []

    # ========================================================
    # SEC PRIMARY SOURCES
    # ========================================================

    try:

        sec_evidence = (
            get_sec_evidence(
                ticker
            )
        )

        evidence.extend(
            sec_evidence
        )

    except Exception as exc:

        evidence.append(
            {
                "type":
                    "retrieval_warning",

                "provider":
                    "SEC",

                "message":
                    str(exc),
            }
        )

    # ========================================================
    # TAVILY CURRENT WEB SOURCES
    # ========================================================

    try:

        tavily_evidence = (
            search_company_web_evidence(

                ticker=ticker,

                company_name=(
                    company_name
                ),

                infrastructure_role=(
                    infrastructure_role
                ),
            )
        )

        evidence.extend(
            tavily_evidence
        )

    except Exception as exc:

        evidence.append(
            {
                "type":
                    "retrieval_warning",

                "provider":
                    "Tavily",

                "message":
                    str(exc),
            }
        )

    evidence = (
        _deduplicate(
            evidence
        )
    )

    _save_cache(
        ticker,
        evidence,
    )

    return evidence


# ============================================================
# PROMPT FORMATTING
# ============================================================

def format_evidence_for_prompt(
    evidence: list[dict[str, Any]],
    max_sources: int = 6,
    max_total_chars: int = 4500,
) -> str:
    """
    Create a compact evidence packet for LLM agents.

    Deliberately limits context size to control token usage.
    """

    blocks: list[str] = []

    current_chars = 0

    source_number = 1

    for item in evidence:

        if (
            item.get("type")
            != "source_evidence"
        ):
            continue

        title = str(
            item.get(
                "source_title",
                "Unknown Source",
            )
        )

        source_type = str(
            item.get(
                "source_type",
                "",
            )
        )

        source_date = str(
            item.get(
                "source_date",
                "",
            )
        )

        url = str(
            item.get(
                "source_url",
                "",
            )
        )

        excerpt = str(
            item.get(
                "excerpt",
                "",
            )
        )

        # Prevent a single filing excerpt from
        # consuming the entire context window.
        excerpt = excerpt[:1200]

        block = (
            f"[SOURCE {source_number}]\n"
            f"Type: {source_type}\n"
            f"Title: {title}\n"
            f"Date: {source_date}\n"
            f"URL: {url}\n"
            f"Evidence: {excerpt}\n"
        )

        if (
            current_chars
            + len(block)
            > max_total_chars
        ):
            break

        blocks.append(
            block
        )

        current_chars += len(
            block
        )

        source_number += 1

        if (
            len(blocks)
            >= max_sources
        ):
            break

    if not blocks:

        return (
            "No external source evidence "
            "was available for this research run."
        )

    return "\n".join(
        blocks
    )