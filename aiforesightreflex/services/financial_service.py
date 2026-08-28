# aiforesightreflex/services/financial_service.py

from typing import Any

import yfinance as yf


def get_company_financials(
    ticker: str,
) -> dict[str, Any]:
    """
    Retrieve basic company and financial information.

    This is currently the MVP financial provider.

    Later this service can be upgraded to use:
    - SEC EDGAR
    - Financial Modeling Prep
    - Finnhub
    - Company filings
    """

    ticker = ticker.upper().strip()

    company = yf.Ticker(ticker)

    info = company.info or {}

    financials = company.financials

    company_name = info.get(
        "longName",
        ticker,
    )

    country = info.get(
        "country",
        "",
    )

    exchange = info.get(
        "exchange",
        "",
    )

    industry = info.get(
        "industry",
        "",
    )

    sector = info.get(
        "sector",
        "",
    )

    business_summary = info.get(
        "longBusinessSummary",
        "",
    )

    revenue = 0.0
    operating_income = 0.0

    try:
        if (
            financials is not None
            and not financials.empty
        ):
            if "Total Revenue" in financials.index:
                revenue = float(
                    financials.loc[
                        "Total Revenue"
                    ].iloc[0]
                )

            if "Operating Income" in financials.index:
                operating_income = float(
                    financials.loc[
                        "Operating Income"
                    ].iloc[0]
                )

    except Exception:
        revenue = 0.0
        operating_income = 0.0

    operating_margin = 0.0

    if revenue:
        operating_margin = (
            operating_income / revenue
        ) * 100

    return {
        "ticker": ticker,
        "company_name": company_name,
        "exchange": exchange,
        "country": country,
        "industry": industry,
        "sector": sector,
        "business_summary": business_summary,
        "revenue": revenue,
        "operating_income": operating_income,
        "operating_margin": operating_margin,
    }