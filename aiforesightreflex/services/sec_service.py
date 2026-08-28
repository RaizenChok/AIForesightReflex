# aiforesightreflex/services/sec_service.py

import os
import re
import time

from functools import lru_cache
from typing import Any

import httpx

from bs4 import BeautifulSoup
from dotenv import load_dotenv


load_dotenv()


SEC_BASE_URL = (
    "https://www.sec.gov"
)

SEC_DATA_URL = (
    "https://data.sec.gov"
)


SEC_USER_AGENT = os.getenv(
    "SEC_USER_AGENT",
    "AIForesight academic-research contact@example.com",
)


SEC_MAX_FILINGS = int(
    os.getenv(
        "SEC_MAX_FILINGS",
        "2",
    )
)


AI_FACTORY_KEYWORDS = [

    "artificial intelligence",

    "AI infrastructure",

    "data center",

    "data centre",

    "hyperscale",

    "accelerator",

    "GPU",

    "AI server",

    "ethernet",

    "InfiniBand",

    "optical networking",

    "transceiver",

    "liquid cooling",

    "cooling",

    "power infrastructure",

    "switchgear",

    "UPS",

    "transformer",

    "backlog",

    "capital expenditure",

    "capex",
]


def _headers() -> dict[str, str]:

    return {
        "User-Agent":
            SEC_USER_AGENT,

        "Accept-Encoding":
            "gzip, deflate",

        "Host":
            "www.sec.gov",
    }


def _data_headers() -> dict[str, str]:

    return {
        "User-Agent":
            SEC_USER_AGENT,

        "Accept-Encoding":
            "gzip, deflate",
    }


@lru_cache(
    maxsize=1
)
def get_sec_ticker_index() -> dict:
    """
    Load the SEC ticker → CIK mapping.

    Cached so Reinitialize doesn't download the index
    for every company.
    """

    url = (
        "https://www.sec.gov/"
        "files/company_tickers.json"
    )

    with httpx.Client(
        timeout=20.0,
        headers=_headers(),
        follow_redirects=True,
    ) as client:

        response = client.get(
            url
        )

        response.raise_for_status()

        return response.json()


def ticker_to_cik(
    ticker: str,
) -> str | None:

    ticker = (
        ticker.strip().upper()
    )

    ticker_index = (
        get_sec_ticker_index()
    )

    for entry in (
        ticker_index.values()
    ):

        if (
            str(
                entry.get(
                    "ticker",
                    "",
                )
            )
            .upper()
            == ticker
        ):

            cik = int(
                entry[
                    "cik_str"
                ]
            )

            return str(
                cik
            ).zfill(10)

    return None


def get_recent_filings(
    ticker: str,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve recent 10-K / 10-Q filings.
    """

    if limit is None:
        limit = SEC_MAX_FILINGS

    cik = ticker_to_cik(
        ticker
    )

    if not cik:
        return []

    url = (
        f"{SEC_DATA_URL}/"
        f"submissions/CIK{cik}.json"
    )

    with httpx.Client(
        timeout=20.0,
        headers=_data_headers(),
        follow_redirects=True,
    ) as client:

        response = client.get(
            url
        )

        response.raise_for_status()

        payload = response.json()

    recent = (
        payload
        .get(
            "filings",
            {},
        )
        .get(
            "recent",
            {},
        )
    )

    forms = recent.get(
        "form",
        [],
    )

    accession_numbers = recent.get(
        "accessionNumber",
        [],
    )

    primary_documents = recent.get(
        "primaryDocument",
        [],
    )

    filing_dates = recent.get(
        "filingDate",
        [],
    )

    company_name = payload.get(
        "name",
        ticker,
    )

    filings: list[
        dict[str, Any]
    ] = []

    for index, form in enumerate(
        forms
    ):

        if form not in {
            "10-K",
            "10-Q",
            "20-F",
            "40-F",
        }:
            continue

        accession = (
            accession_numbers[index]
        )

        accession_clean = (
            accession.replace(
                "-",
                "",
            )
        )

        document = (
            primary_documents[index]
        )

        cik_integer = str(
            int(cik)
        )

        filing_url = (
            f"{SEC_BASE_URL}/"
            "Archives/edgar/data/"
            f"{cik_integer}/"
            f"{accession_clean}/"
            f"{document}"
        )

        filings.append(
            {
                "ticker":
                    ticker,

                "company_name":
                    company_name,

                "form":
                    form,

                "filing_date":
                    filing_dates[index],

                "accession_number":
                    accession,

                "url":
                    filing_url,
            }
        )

        if len(
            filings
        ) >= limit:
            break

    return filings


def fetch_filing_text(
    filing_url: str,
) -> str:
    """
    Download an SEC filing and convert HTML to plain text.
    """

    with httpx.Client(
        timeout=30.0,
        headers=_headers(),
        follow_redirects=True,
    ) as client:

        response = client.get(
            filing_url
        )

        response.raise_for_status()

        html = response.text

    # Respect SEC access rates when running batches.
    time.sleep(
        0.12
    )

    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    for tag in soup(
        [
            "script",
            "style",
            "noscript",
        ]
    ):
        tag.decompose()

    text = soup.get_text(
        separator=" "
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def extract_relevant_excerpts(
    text: str,
    max_excerpts: int = 4,
    context_chars: int = 700,
) -> list[str]:
    """
    Pull compact AI Factory relevant excerpts from filing text.
    """

    lower_text = (
        text.lower()
    )

    excerpts: list[str] = []

    used_ranges: list[
        tuple[int, int]
    ] = []

    for keyword in (
        AI_FACTORY_KEYWORDS
    ):

        search_from = 0

        keyword_lower = (
            keyword.lower()
        )

        while True:

            position = (
                lower_text.find(
                    keyword_lower,
                    search_from,
                )
            )

            if position < 0:
                break

            start = max(
                0,
                position
                - context_chars,
            )

            end = min(
                len(text),
                position
                + len(keyword)
                + context_chars,
            )

            overlaps = any(
                start < old_end
                and end > old_start
                for (
                    old_start,
                    old_end,
                ) in used_ranges
            )

            if not overlaps:

                excerpt = (
                    text[
                        start:end
                    ]
                    .strip()
                )

                excerpts.append(
                    excerpt
                )

                used_ranges.append(
                    (
                        start,
                        end,
                    )
                )

            if len(
                excerpts
            ) >= max_excerpts:

                return excerpts

            search_from = (
                position
                + len(
                    keyword_lower
                )
            )

    return excerpts


def get_sec_evidence(
    ticker: str,
) -> list[dict[str, Any]]:
    """
    Collect source-backed AI Factory evidence from SEC filings.
    """

    filings = (
        get_recent_filings(
            ticker
        )
    )

    evidence: list[
        dict[str, Any]
    ] = []

    for filing in filings:

        try:

            text = (
                fetch_filing_text(
                    filing["url"]
                )
            )

            excerpts = (
                extract_relevant_excerpts(
                    text
                )
            )

            for excerpt in excerpts:

                evidence.append(
                    {
                        "type":
                            "source_evidence",

                        "agent":
                            "evidence_retrieval",

                        "source_type":
                            "SEC filing",

                        "source_title":
                            (
                                f"{filing['company_name']} "
                                f"{filing['form']}"
                            ),

                        "source_url":
                            filing["url"],

                        "source_date":
                            filing[
                                "filing_date"
                            ],

                        "excerpt":
                            excerpt,

                        "confidence":
                            1.0,
                    }
                )

        except Exception:
            # One unavailable filing should not kill
            # the entire research graph.
            continue

    return evidence