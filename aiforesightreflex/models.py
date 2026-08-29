# aiforesightreflex/models.py

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


# ============================================================
# COMPANY RESEARCH
# ============================================================

class CompanyResearch(SQLModel, table=True):
    """
    Persistent company-level AI Factory research result.

    One row represents the latest research state for a company.
    """

    __tablename__ = "company_research"

    # --------------------------------------------------------
    # PRIMARY KEY
    # --------------------------------------------------------

    id: Optional[int] = Field(
        default=None,
        primary_key=True,
    )

    # --------------------------------------------------------
    # COMPANY
    # --------------------------------------------------------

    ticker: str = Field(
        index=True,
        unique=True,
    )

    company_name: str = "Unknown"

    exchange: str = ""

    country: str = ""

    # --------------------------------------------------------
    # AI FACTORY CLASSIFICATION
    # --------------------------------------------------------

    primary_infrastructure_role: str = "Unclassified"

    segment_weight: float = 0.0

    # --------------------------------------------------------
    # AI FACTORY EXPOSURE
    # --------------------------------------------------------

    ai_factory_exposure: float = 0.0

    exposure_confidence: float = 0.0

    # --------------------------------------------------------
    # FINANCIAL DATA
    # --------------------------------------------------------

    revenue: float = 0.0

    operating_income: float = 0.0

    operating_margin: float = 0.0

    margin_score: int = 0

    # --------------------------------------------------------
    # MOAT
    # --------------------------------------------------------

    moat_score: float = 0.0

    moat_narrative: str = ""

    # --------------------------------------------------------
    # GROWTH
    # --------------------------------------------------------

    forecast_cagr: float = 0.0

    growth_catalysts: str = ""

    growth_confidence: float = 0.0

    # --------------------------------------------------------
    # RISK
    # --------------------------------------------------------

    risk_level: str = "Pending"

    risk_adjustment: float = 1.0

    risk_factors: str = ""

    # --------------------------------------------------------
    # SCORING
    # --------------------------------------------------------

    tafgs_score: float = 0.0

    risk_adjusted_tafgs_score: float = 0.0

    rank: Optional[int] = None

    # --------------------------------------------------------
    # RESEARCH STATUS
    # --------------------------------------------------------

    research_status: str = "bootstrap"

    confidence: float = 0.0

    # --------------------------------------------------------
    # TIMESTAMPS
    # --------------------------------------------------------

    created_at: datetime = Field(
        default_factory=lambda:
            datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda:
            datetime.now(timezone.utc)
    )


# ============================================================
# RESEARCH EVIDENCE
# ============================================================

class ResearchEvidence(SQLModel, table=True):
    """
    Primary-source evidence collected during company research.

    Each row represents one evidence excerpt/source used by
    AIForesight agents.
    """

    __tablename__ = "research_evidence"

    # --------------------------------------------------------
    # PRIMARY KEY
    # --------------------------------------------------------

    id: Optional[int] = Field(
        default=None,
        primary_key=True,
    )

    # --------------------------------------------------------
    # COMPANY REFERENCE
    # --------------------------------------------------------

    ticker: str = Field(
        index=True,
    )

    # --------------------------------------------------------
    # AGENT / SOURCE
    # --------------------------------------------------------

    agent_name: str = "evidence_retrieval"

    source_type: str = ""

    source_title: str = ""

    source_url: str = ""

    source_date: str = ""

    # --------------------------------------------------------
    # EVIDENCE
    # --------------------------------------------------------

    claim: str = ""

    excerpt: str = ""

    confidence: float = 1.0

    # --------------------------------------------------------
    # TIMESTAMP
    # --------------------------------------------------------

    created_at: datetime = Field(
        default_factory=lambda:
            datetime.now(timezone.utc)
    )