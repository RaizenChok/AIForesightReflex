# aiforesightreflex/state.py

from typing import Any, NotRequired, TypedDict


class AIForesightState(TypedDict):

    # ========================================================
    # COMPANY
    # ========================================================

    company_ticker: str

    company_name: NotRequired[str]
    exchange: NotRequired[str]
    country: NotRequired[str]
    industry: NotRequired[str]
    sector: NotRequired[str]
    business_summary: NotRequired[str]

    # ========================================================
    # AI FACTORY CLASSIFICATION
    # ========================================================

    infrastructure_role: NotRequired[str]
    segment_weight: NotRequired[float]

    # ========================================================
    # AI FACTORY EXPOSURE
    # ========================================================

    ai_factory_exposure: NotRequired[float]
    exposure_confidence: NotRequired[float]
    exposure_rationale: NotRequired[str]

    # ========================================================
    # FINANCIAL DATA
    # ========================================================

    revenue: NotRequired[float]
    operating_income: NotRequired[float]
    operating_margin: NotRequired[float]

    historical_revenue: NotRequired[list[dict[str, Any]]]
    historical_operating_margin: NotRequired[list[dict[str, Any]]]
    historical_growth: NotRequired[list[dict[str, Any]]]
    financial_trends: NotRequired[dict[str, float]]
    financial_model_version: NotRequired[str]

    is_publicly_listed: NotRequired[bool]
    eligibility_status: NotRequired[str]
    eligibility_reason: NotRequired[str]
    secondary_infrastructure_roles: NotRequired[list[str]]

    revenue_growth: NotRequired[float]
    earnings_growth: NotRequired[float]

    recent_news_titles: NotRequired[list[str]]

    margin_score: NotRequired[int]

    # ========================================================
    # MOAT
    # ========================================================

    moat_score: NotRequired[float]
    moat_narrative: NotRequired[str]

    # ========================================================
    # GROWTH
    # ========================================================

    forecast_cagr: NotRequired[float]
    base_growth_cagr: NotRequired[float]
    upside_growth_cagr: NotRequired[float]
    downside_growth_cagr: NotRequired[float]

    growth_catalysts: NotRequired[list[str]]

    growth_confidence: NotRequired[float]
    forecast_inputs: NotRequired[dict[str, Any]]
    forecast_formula_version: NotRequired[str]

    # ========================================================
    # RISK
    # ========================================================

    risk_level: NotRequired[str]

    risk_adjustment: NotRequired[float]

    risk_factors: NotRequired[list[str]]
    risk_discounts: NotRequired[dict[str, float]]

    # ========================================================
    # SCORING
    # ========================================================

    tafgs_score: NotRequired[float]

    risk_adjusted_tafgs_score: NotRequired[float]

    rank: NotRequired[int]

    # ========================================================
    # VALIDATION
    # ========================================================

    validation_status: NotRequired[str]

    validation_feedback: NotRequired[str]

    # ========================================================
    # EVIDENCE
    # ========================================================

    evidence: NotRequired[
        list[dict[str, Any]]
    ]

    source_count: NotRequired[int]
    force_refresh: NotRequired[bool]

    # ========================================================
    # REPORT
    # ========================================================

    report: NotRequired[str]
    report_json: NotRequired[dict[str, Any]]

    # ========================================================
    # UI LOGS
    # ========================================================

    logs: NotRequired[list[str]]