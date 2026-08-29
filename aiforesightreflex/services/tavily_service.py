# aiforesightreflex/services/tavily_service.py

import os
import time

from typing import Any

import httpx

from dotenv import load_dotenv


load_dotenv()


TAVILY_API_URL = (
    "https://api.tavily.com/search"
)


TAVILY_API_KEY = os.getenv(
    "TAVILY_API_KEY",
    "",
)


TAVILY_SEARCH_DEPTH = os.getenv(
    "TAVILY_SEARCH_DEPTH",
    "basic",
)


TAVILY_MAX_RESULTS = int(
    os.getenv(
        "TAVILY_MAX_RESULTS",
        "5",
    )
)


TAVILY_CACHE_MINUTES = int(
    os.getenv(
        "TAVILY_CACHE_MINUTES",
        "360",
    )
)


# ============================================================
# SMALL IN-MEMORY CACHE
# ============================================================

_CACHE: dict[
    str,
    tuple[
        float,
        list[dict[str, Any]],
    ],
] = {}


def _cache_get(
    key: str,
):

    cached = _CACHE.get(
        key
    )

    if cached is None:
        return None

    created_at, results = (
        cached
    )

    max_age_seconds = (
        TAVILY_CACHE_MINUTES
        * 60
    )

    if (
        time.time()
        - created_at
        > max_age_seconds
    ):

        _CACHE.pop(
            key,
            None,
        )

        return None

    return results


def _cache_set(
    key: str,
    results: list[
        dict[str, Any]
    ],
) -> None:

    _CACHE[key] = (
        time.time(),
        results,
    )


# ============================================================
# SEARCH
# ============================================================

def search_company_web_evidence(
    ticker: str,
    company_name: str = "",
    infrastructure_role: str = "",
) -> list[dict[str, Any]]:
    """
    Retrieve current web evidence for an AI Factory company.

    One Tavily Basic request per company by default.
    """

    if not TAVILY_API_KEY:
        return []

    ticker = (
        ticker
        .strip()
        .upper()
    )

    company_name = (
        company_name.strip()
        or ticker
    )

    query = (
        f'"{company_name}" {ticker} '
        f'"{infrastructure_role}" '
        "AI data center infrastructure "
        "hyperscale backlog orders revenue "
        "capital expenditure investor relations"
    )

    cache_key = (
        query.lower()
    )

    cached = _cache_get(
        cache_key
    )

    if cached is not None:
        return cached

    payload = {
        "query":
            query,

        "search_depth":
            TAVILY_SEARCH_DEPTH,

        "max_results":
            TAVILY_MAX_RESULTS,

        "include_answer":
            False,

        "include_raw_content":
            False,

        "include_images":
            False,
    }

    headers = {
        "Authorization":
            f"Bearer {TAVILY_API_KEY}",

        "Content-Type":
            "application/json",
    }

    with httpx.Client(
        timeout=30.0,
        follow_redirects=True,
    ) as client:

        response = client.post(
            TAVILY_API_URL,
            json=payload,
            headers=headers,
        )

        response.raise_for_status()

        data = response.json()

    evidence: list[
        dict[str, Any]
    ] = []

    for result in (
        data.get(
            "results",
            [],
        )
    ):

        title = str(
            result.get(
                "title",
                "",
            )
        )

        url = str(
            result.get(
                "url",
                "",
            )
        )

        content = str(
            result.get(
                "content",
                "",
            )
        )

        score = float(
            result.get(
                "score",
                0.6,
            )
            or 0.6
        )

        if not content:
            continue

        evidence.append(
            {
                "type":
                    "source_evidence",

                "agent":
                    "tavily_retrieval",

                "source_type":
                    "Web search",

                "source_title":
                    title,

                "source_url":
                    url,

                "source_date":
                    "",

                "excerpt":
                    content,

                "confidence":
                    max(
                        0.0,
                        min(
                            1.0,
                            score,
                        ),
                    ),
            }
        )

    _cache_set(
        cache_key,
        evidence,
    )

    return evidence