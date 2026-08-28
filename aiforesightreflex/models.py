# aiforesightreflex/models.py

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class CompanyResearch(SQLModel, table=True):

    __tablename__ = "company_research"

    id: Optional[int] = Field(
        default=None,
        primary_key=True,
    )

    # --------------------------------------------
    # COMPANY
    # --------------------------------------------

    ticker: str = Field(
        index=True,
        unique=True,
    )

    company_name: str = "Unknown"

    exchange: str = ""

    country: str = ""

    # --------------------------------------------
    # AI FACTORY CLASSIFICATION
    # --------------------------------------------

    primary_infrastructure_role: str = "Unclassified"

    segment_weight: float = 0.0

    ai_factory_exposure: float = 0.0

    exposure_confidence: float = 0.0

    # --------------------------------------------
    # FINANCIAL
    # --------------------------------------------

    revenue: float = 0.0

    operating_income: float = 0.0

    operating_margin: float = 0.0

    margin_score: int = 0

    # --------------------------------------------
    # MOAT
    # --------------------------------------------

    moat_score: float = 0.0

    moat_narrative: str = ""

    # --------------------------------------------
    # GROWTH
    # --------------------------------------------

    forecast_cagr: float = 0.0

    growth_catalysts: str = ""

    growth_confidence: float = 0.0

    # --------------------------------------------
    # RISK
    # --------------------------------------------

    risk_level: str = "Unknown"

    risk_adjustment: float = 1.0

    risk_factors: str = ""

    # --------------------------------------------
    # FINAL SCORE
    # --------------------------------------------

    tafgs_score: float = 0.0
    
    risk_adjusted_tafgs_score: float = 0.0

    rank: Optional[int] = None

    # --------------------------------------------
    # STATUS
    # --------------------------------------------

    research_status: str = "pending"

    confidence: float = 0.0

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )