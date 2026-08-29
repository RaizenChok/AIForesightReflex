# aiforesightreflex/services/financial_service.py

from typing import Any


def _to_percent(
    value: Any,
) -> float:
    """
    Convert decimal growth values such as 0.25
    into percentage values such as 25.0.
    """

    if value is None:
        return 0.0

    try:
        return float(value) * 100
    except (TypeError, ValueError):
        return 0.0


def get_company_financials(
    ticker: str,
) -> dict[str, Any]:

    # Lazy import prevents NumPy/OpenBLAS from loading
    # when Reflex merely compiles the application.
    import yfinance as yf

    ticker = (
        ticker
        .strip()
        .upper()
    )

    if not ticker:
        raise ValueError(
            "Ticker cannot be empty."
        )

    company = yf.Ticker(
        ticker
    )

    # ========================================================
    # COMPANY PROFILE
    # ========================================================

    try:
        info = company.info or {}
    except Exception:
        info = {}

    company_name = info.get(
        "longName",
        ticker,
    )

    exchange = info.get(
        "exchange",
        "",
    )

    country = info.get(
        "country",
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

    revenue_growth = _to_percent(
        info.get(
            "revenueGrowth"
        )
    )

    earnings_growth = _to_percent(
        info.get(
            "earningsGrowth"
        )
    )

    # ========================================================
    # FINANCIAL STATEMENTS
    # ========================================================

    revenue = 0.0
    operating_income = 0.0
    operating_margin = 0.0

    try:

        financials = (
            company.financials
        )

        if (
            financials is not None
            and not financials.empty
        ):

            if (
                "Total Revenue"
                in financials.index
            ):

                revenue_value = (
                    financials.loc[
                        "Total Revenue"
                    ].iloc[0]
                )

                revenue = float(
                    revenue_value
                )

            if (
                "Operating Income"
                in financials.index
            ):

                operating_income_value = (
                    financials.loc[
                        "Operating Income"
                    ].iloc[0]
                )

                operating_income = float(
                    operating_income_value
                )

    except Exception:
        pass

    if revenue:

        operating_margin = (
            operating_income
            / revenue
        ) * 100

    # ========================================================
    # RECENT NEWS TITLES
    # ========================================================

    recent_news_titles: list[str] = []

    try:

        news_items = (
            company.news or []
        )

        for item in news_items[:5]:

            title = ""

            if isinstance(
                item,
                dict,
            ):

                title = str(
                    item.get(
                        "title",
                        "",
                    )
                    or ""
                )

                if (
                    not title
                    and isinstance(
                        item.get(
                            "content"
                        ),
                        dict,
                    )
                ):

                    title = str(
                        item[
                            "content"
                        ].get(
                            "title",
                            "",
                        )
                        or ""
                    )

            if title:
                recent_news_titles.append(
                    title
                )

    except Exception:
        pass

    return {

        "ticker":
            ticker,

        "company_name":
            company_name,

        "exchange":
            exchange,

        "country":
            country,

        "industry":
            industry,

        "sector":
            sector,

        "business_summary":
            business_summary,

        "revenue":
            revenue,

        "operating_income":
            operating_income,

        "operating_margin":
            operating_margin,

        "revenue_growth":
            revenue_growth,

        "earnings_growth":
            earnings_growth,

        "recent_news_titles":
            recent_news_titles,
    }