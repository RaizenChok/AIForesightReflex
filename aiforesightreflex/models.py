# aiforesightreflex/models.py

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class ResearchRun(SQLModel, table=True):
    """One auditable execution of the company research pipeline."""

    __tablename__ = "research_run"

    id: Optional[int] = Field(default=None, primary_key=True)
    ticker: str = Field(index=True)
    status: str = "running"
    error_message: str = ""
    started_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    completed_at: Optional[datetime] = None


class ResearchSnapshot(SQLModel, table=True):
    """Immutable state snapshot emitted during a research run."""

    __tablename__ = "research_snapshot"

    id: Optional[int] = Field(default=None, primary_key=True)
    research_run_id: int = Field(index=True)
    ticker: str = Field(index=True)
    node_name: str = ""
    state_json: str = "{}"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResearchAgentOutput(SQLModel, table=True):
    """Durable output and status for one graph agent invocation."""

    __tablename__ = "research_agent_output"

    id: Optional[int] = Field(default=None, primary_key=True)
    research_run_id: int = Field(index=True)
    ticker: str = Field(index=True)
    agent_name: str = Field(index=True)
    output_json: str = "{}"
    status: str = "completed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ForecastRevision(SQLModel, table=True):
    """Historical forecast values for revision analysis."""

    __tablename__ = "forecast_revision"

    id: Optional[int] = Field(default=None, primary_key=True)
    research_run_id: int = Field(index=True)
    ticker: str = Field(index=True)
    base_cagr: float = 0.0
    upside_cagr: float = 0.0
    downside_cagr: float = 0.0
    prior_base_cagr: Optional[float] = None
    assumptions_json: str = "{}"
    formula_version: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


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

    research_run_id: Optional[int] = Field(
        default=None,
        index=True,
    )

    company_name: str = "Unknown"

    exchange: str = ""

    country: str = ""

    is_publicly_listed: bool = False
    eligibility_status: str = "pending"
    eligibility_reason: str = ""

    # --------------------------------------------------------
    # AI FACTORY CLASSIFICATION
    # --------------------------------------------------------

    primary_infrastructure_role: str = "Unclassified"

    secondary_infrastructure_roles: str = ""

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

    historical_revenue: str = "[]"
    historical_operating_margin: str = "[]"
    historical_growth: str = "[]"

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
    base_growth_cagr: float = 0.0
    upside_growth_cagr: float = 0.0
    downside_growth_cagr: float = 0.0

    growth_catalysts: str = ""

    growth_confidence: float = 0.0

    # --------------------------------------------------------
    # RISK
    # --------------------------------------------------------

    risk_level: str = "Pending"

    risk_adjustment: float = 1.0

    risk_factors: str = ""
    risk_discounts: str = ""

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
    report_markdown: str = ""
    report_json: str = "{}"

    score_provenance: str = "{}"
    score_inputs: str = "{}"
    score_formula_version: str = ""
    exposure_reconciliation: str = "{}"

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

    research_run_id: Optional[int] = Field(
        default=None,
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