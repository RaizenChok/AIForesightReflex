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

    growth_catalysts: NotRequired[list[str]]

    growth_confidence: NotRequired[float]

    # ========================================================
    # RISK
    # ========================================================

    risk_level: NotRequired[str]

    risk_adjustment: NotRequired[float]

    risk_factors: NotRequired[list[str]]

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

    # ========================================================
    # REPORT
    # ========================================================

    report: NotRequired[str]

    # ========================================================
    # UI LOGS
    # ========================================================

    logs: NotRequired[list[str]]