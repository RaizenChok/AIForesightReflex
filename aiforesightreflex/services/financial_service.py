# aiforesightreflex/services/financial_service.py

from typing import Any


FINANCIAL_MODEL_VERSION = "historical-trends-v1"


def summarize_financial_trends(
    historical_growth: list[dict[str, Any]],
    historical_operating_margin: list[dict[str, Any]],
) -> dict[str, float]:
    """Return average and latest changes used by the forecast model."""

    growth = [float(item.get("growth", 0) or 0) for item in historical_growth]
    margins = [
        float(item.get("operating_margin", 0) or 0)
        for item in historical_operating_margin
    ]
    return {
        "average_revenue_growth": round(sum(growth) / len(growth), 2) if growth else 0.0,
        "latest_revenue_growth": round(growth[0], 2) if growth else 0.0,
        "margin_trend": round(margins[0] - margins[-1], 2) if len(margins) > 1 else 0.0,
        "latest_operating_margin": round(margins[0], 2) if margins else 0.0,
    }


def build_forecast_scenarios(
    current_forecast_cagr: float,
    historical_growth: list[dict[str, Any]],
    historical_operating_margin: list[dict[str, Any]],
) -> dict[str, Any]:
    """Blend the model forecast with observed trends and retain its inputs."""

    trends = summarize_financial_trends(historical_growth, historical_operating_margin)
    baseline = float(current_forecast_cagr or 0)
    if trends["average_revenue_growth"]:
        baseline = (baseline + trends["average_revenue_growth"]) / 2
    margin_factor = 1 + max(min(trends["margin_trend"] / 100, 0.15), -0.15)
    base = max(baseline * margin_factor, 0.0)
    return {
        "base": round(base, 2),
        "upside": round(min(base * 1.35, 150), 2),
        "downside": round(max(base * 0.55, 0), 2),
        "inputs": {"current_forecast_cagr": current_forecast_cagr, **trends},
        "formula_version": FINANCIAL_MODEL_VERSION,
    }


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
    historical_revenue: list[dict[str, Any]] = []
    historical_operating_margin: list[dict[str, Any]] = []
    historical_growth: list[dict[str, Any]] = []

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

                revenue = float(revenue_value)

            if (
                "Operating Income"
                in financials.index
            ):

                operating_income_value = (
                    financials.loc[
                        "Operating Income"
                    ].iloc[0]
                )

                operating_income = float(operating_income_value)

            for period, value in financials.loc["Total Revenue"].items():
                historical_revenue.append({
                    "period": str(period),
                    "revenue": float(value),
                })

            if "Operating Income" in financials.index:
                for period, value in financials.loc["Operating Income"].items():
                    period_revenue = financials.loc["Total Revenue"].get(period, 0)
                    margin = (float(value) / float(period_revenue) * 100) if period_revenue else 0.0
                    historical_operating_margin.append({
                        "period": str(period),
                        "operating_margin": round(margin, 2),
                    })

            for current, previous in zip(historical_revenue, historical_revenue[1:]):
                prior_revenue = previous["revenue"]
                historical_growth.append({
                    "period": current["period"],
                    "growth": round((current["revenue"] / prior_revenue - 1) * 100, 2)
                    if prior_revenue else 0.0,
                })

    except Exception:
        pass

    if revenue:

        operating_margin = (
            operating_income
            / revenue
        ) * 100

    trends = summarize_financial_trends(
        historical_growth,
        historical_operating_margin,
    )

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

        "historical_revenue": historical_revenue,

        "historical_operating_margin": historical_operating_margin,

        "historical_growth": historical_growth,

        "revenue_growth":
            revenue_growth,

        "earnings_growth":
            earnings_growth,

        "financial_trends": trends,
        "financial_model_version": FINANCIAL_MODEL_VERSION,

        "recent_news_titles":
            recent_news_titles,
    }