# aiforesightreflex/aiforesightreflex.py

from datetime import datetime, timezone
from typing import Any

import reflex as rx
from sqlmodel import (
    delete,
    select,
)

from .graph import app_graph
from .models import (
    CompanyResearch,
    ResearchEvidence,
)  
from .state import AIForesightState
from .universe import AI_FACTORY_CANDIDATE_UNIVERSE
from .services.bootstrap_service import bootstrap_company_universe


# ============================================================
# DATABASE PERSISTENCE
# ============================================================

def save_research_result(
    result: dict[str, Any],
) -> None:
    """
    Insert or update a CompanyResearch record.

    Existing records are updated by ticker.
    New records are inserted automatically.
    """

    ticker = (
        str(
            result.get(
                "company_ticker",
                "",
            )
        )
        .strip()
        .upper()
    )

    if not ticker:
        return

    with rx.session() as session:

        existing = session.exec(
            select(CompanyResearch).where(
                CompanyResearch.ticker == ticker
            )
        ).first()

        if existing is None:
            existing = CompanyResearch(
                ticker=ticker,
            )
            

        # ----------------------------------------------------
        # COMPANY INFORMATION
        # ----------------------------------------------------

        existing.company_name = str(
            result.get(
                "company_name",
                existing.company_name,
            )
            or existing.company_name
        )

        existing.exchange = str(
            result.get(
                "exchange",
                existing.exchange,
            )
            or ""
        )

        existing.country = str(
            result.get(
                "country",
                existing.country,
            )
            or ""
        )

        existing.primary_infrastructure_role = str(
            result.get(
                "infrastructure_role",
                existing.primary_infrastructure_role,
            )
            or existing.primary_infrastructure_role
        )

        # ----------------------------------------------------
        # AI FACTORY EXPOSURE
        # ----------------------------------------------------

        existing.ai_factory_exposure = float(
            result.get(
                "ai_factory_exposure",
                existing.ai_factory_exposure,
            )
            or 0.0
        )

        existing.exposure_confidence = float(
            result.get(
                "exposure_confidence",
                existing.exposure_confidence,
            )
            or 0.0
        )

        # ----------------------------------------------------
        # FINANCIAL DATA
        # ----------------------------------------------------

        existing.revenue = float(
            result.get(
                "revenue",
                existing.revenue,
            )
            or 0.0
        )

        existing.operating_income = float(
            result.get(
                "operating_income",
                existing.operating_income,
            )
            or 0.0
        )

        existing.operating_margin = float(
            result.get(
                "operating_margin",
                existing.operating_margin,
            )
            or 0.0
        )

        existing.margin_score = int(
            result.get(
                "margin_score",
                existing.margin_score,
            )
            or 0
        )

        # ----------------------------------------------------
        # MOAT
        # ----------------------------------------------------

        existing.moat_score = float(
            result.get(
                "moat_score",
                existing.moat_score,
            )
            or 0.0
        )

        existing.moat_narrative = str(
            result.get(
                "moat_narrative",
                existing.moat_narrative,
            )
            or ""
        )

        # ----------------------------------------------------
        # GROWTH
        # ----------------------------------------------------

        existing.forecast_cagr = float(
            result.get(
                "forecast_cagr",
                existing.forecast_cagr,
            )
            or 0.0
        )

        catalysts = result.get(
            "growth_catalysts"
        )

        if isinstance(
            catalysts,
            list,
        ):
            existing.growth_catalysts = (
                " | ".join(
                    str(item)
                    for item in catalysts
                )
            )

        elif isinstance(
            catalysts,
            str,
        ):
            existing.growth_catalysts = catalysts

        existing.growth_confidence = float(
            result.get(
                "growth_confidence",
                existing.growth_confidence,
            )
            or 0.0
        )

        # ----------------------------------------------------
        # RISK
        # ----------------------------------------------------

        existing.risk_level = str(
            result.get(
                "risk_level",
                existing.risk_level,
            )
            or "Unknown"
        )

        existing.risk_adjustment = float(
            result.get(
                "risk_adjustment",
                existing.risk_adjustment,
            )
            or 1.0
        )

        risks = result.get(
            "risk_factors"
        )

        if isinstance(
            risks,
            list,
        ):
            existing.risk_factors = (
                " | ".join(
                    str(item)
                    for item in risks
                )
            )

        elif isinstance(
            risks,
            str,
        ):
            existing.risk_factors = risks

        # ----------------------------------------------------
        # FINAL SCORE
        # ----------------------------------------------------

        existing.tafgs_score = float(
            result.get(
                "tafgs_score",
                existing.tafgs_score,
            )
            or 0.0
        )

        existing.risk_adjusted_tafgs_score = float(
            result.get(
             "risk_adjusted_tafgs_score",
                existing.risk_adjusted_tafgs_score,
            )
             or 0.0
        )

        # ----------------------------------------------------
        # STATUS / TIMESTAMP
        # ----------------------------------------------------

        role = result.get(
            "infrastructure_role",
            existing.primary_infrastructure_role,
        )

        validation_status = result.get(
            "validation_status",
            "",
        )

        if role == "Not Eligible":
            existing.research_status = "not_eligible"
        elif validation_status == "PASS":
            existing.research_status = "complete"
        else:
            existing.research_status = "needs_review"

        existing.updated_at = datetime.now(timezone.utc)

        confidence_values = []

        exposure_confidence = result.get(
            "exposure_confidence"
        )
        if exposure_confidence is not None:
            confidence_values.append(float(exposure_confidence))

        growth_confidence = result.get(
            "growth_confidence"
        )
        if growth_confidence is not None:
            confidence_values.append(float(growth_confidence))

        if confidence_values:
            existing.confidence = round(
                sum(confidence_values) / len(confidence_values),
                2,
            )

        session.add(existing)
        session.commit()


def save_research_evidence(
    ticker: str,
    evidence: list[dict[str, Any]],
) -> None:
    """
    Replace stored evidence for a company's latest research run.
    """

    ticker = ticker.strip().upper()

    if not ticker:
        return

    with rx.session() as session:
        session.exec(
            delete(ResearchEvidence).where(
                ResearchEvidence.ticker == ticker
            )
        )

        for item in evidence:

            if (
                item.get("type")
                != "source_evidence"
            ):
                continue

            record = ResearchEvidence(

                ticker=ticker,

                agent_name=str(
                    item.get(
                        "agent",
                        "evidence_retrieval",
                    )
                ),

                source_type=str(
                    item.get(
                        "source_type",
                        "",
                    )
                ),

                source_title=str(
                    item.get(
                        "source_title",
                        "",
                    )
                ),

                source_url=str(
                    item.get(
                        "source_url",
                        "",
                    )
                ),

                source_date=str(
                    item.get(
                        "source_date",
                        "",
                    )
                ),

                excerpt=str(
                    item.get(
                        "excerpt",
                        "",
                    )
                ),

                confidence=float(
                    item.get(
                        "confidence",
                        1.0,
                    )
                ),
            )

            session.add(
                record
            )

        session.commit()

def recompute_ranks() -> None:
    """
    Rank eligible companies by risk-adjusted TAFGS.
    """

    with rx.session() as session:

        companies = session.exec(

            select(
                CompanyResearch
            )
            .where(
                CompanyResearch
                .primary_infrastructure_role
                != "Not Eligible"
            )
            .order_by(
                CompanyResearch
                .risk_adjusted_tafgs_score
                .desc(),

                CompanyResearch
                .tafgs_score
                .desc(),

                CompanyResearch
                .ticker
                .asc(),
            )
        ).all()

        for position, company in enumerate(
            companies,
            start=1,
        ):

            company.rank = position

            session.add(
                company
            )

        session.commit()


# ============================================================
# DASHBOARD STATE
# ============================================================

class DashboardState(rx.State):
    """
    Main Reflex state for:

    - single-company research
    - live agent logs
    - ranking retrieval
    - full universe refresh
    """

    # --------------------------------------------------------
    # USER INPUT
    # --------------------------------------------------------

    current_ticker: str = ""

    # --------------------------------------------------------
    # EXECUTION
    # --------------------------------------------------------

    logs: list[str] = []

    is_processing: bool = False

    is_reinitializing: bool = False

    # --------------------------------------------------------
    # RANKINGS
    # --------------------------------------------------------

    top_companies: list[CompanyResearch] = []

    # --------------------------------------------------------
    # REFRESH PROGRESS
    # --------------------------------------------------------

    refresh_progress: int = 0

    refresh_total: int = 0

    # --------------------------------------------------------
    # COMPUTED STATE
    # --------------------------------------------------------

    @rx.var
    def refresh_percent(
        self,
    ) -> int:
        """
        Percentage used by the Reinitialize progress bar.
        """

        if self.refresh_total <= 0:
            return 0

        return int(
            (
                self.refresh_progress
                / self.refresh_total
            )
            * 100
        )

    # --------------------------------------------------------
    # INPUT HANDLER
    # --------------------------------------------------------

    def set_current_ticker(
        self,
        ticker: str,
    ) -> None:

        self.current_ticker = (
            ticker
            .strip()
            .upper()
        )


    def initialize_dashboard(
        self,
    ) -> None:
        """
        Ensure the initial company universe exists and load
        the dashboard immediately.
        """

        inserted = (
            bootstrap_company_universe()
        )

        self.load_rankings()

        if inserted > 0:

            self.logs = [
                f"Initialized {inserted} "
                "AI Factory candidate companies."
            ]

    # --------------------------------------------------------
    # LOAD TOP 20
    # --------------------------------------------------------

    def load_rankings(
    self,
) -> None:

     with rx.session() as session:

        self.top_companies = (
            session.exec(

                select(
                    CompanyResearch
                )
                .where(
                    CompanyResearch
                    .primary_infrastructure_role
                    != "Not Eligible"
                )
                .order_by(
                    CompanyResearch
                    .risk_adjusted_tafgs_score
                    .desc(),

                    CompanyResearch
                    .tafgs_score
                    .desc(),

                    CompanyResearch
                    .ticker
                    .asc(),
                )
                .limit(20)

            )
            .all()
        )

    # --------------------------------------------------------
    # RUN RESEARCH FOR ONE COMPANY
    # --------------------------------------------------------

    async def run_research(
        self,
    ):
        """
        Run the LangGraph research pipeline for one ticker.
        """

        ticker = (
            self.current_ticker
            .strip()
            .upper()
        )

        if not ticker:

            self.logs = [
                "Please enter a company ticker."
            ]

            return

        if self.is_processing:

            return

        self.is_processing = True

        self.logs = [
            f"Initiating research on {ticker}..."
        ]

        yield

        initial_state: AIForesightState = {
            "company_ticker": ticker,
            "logs": [],
            "evidence": [],
        }

        # Important:
        # This must exist BEFORE streaming graph output.
        final_state: dict[str, Any] = {
            "company_ticker": ticker,
        }

        try:

            async for output in (
                app_graph.astream(
                    initial_state
                )
            ):

                for (
                    node_name,
                    node_state,
                ) in output.items():

                    if not isinstance(
                        node_state,
                        dict,
                    ):
                        continue

                    # Merge each agent's output into
                    # the accumulated research state.
                    final_state.update(
                        node_state
                    )

                    # Add node logs to the UI.
                    node_logs = (
                        node_state.get(
                            "logs",
                            [],
                        )
                    )

                    for log_entry in (
                        node_logs
                    ):

                        self.logs.append(
                            str(
                                log_entry
                            )
                        )

                    yield

            # ------------------------------------------------
            # SAVE FINAL RESULT
            # ------------------------------------------------

            save_research_result(
                final_state
            )

            save_research_evidence(
            ticker,
            final_state.get(
              "evidence",
             [],
            ),
        )

            recompute_ranks()

            self.load_rankings()

            self.logs.append(
                f"✓ {ticker} research updated."
            )

        except Exception as exc:

            self.logs.append(
                "[ERROR] Research failed: "
                f"{type(exc).__name__}: "
                f"{exc}"
            )

        finally:

            self.is_processing = False

            yield

    # --------------------------------------------------------
    # REINITIALIZE AI FACTORY UNIVERSE
    # --------------------------------------------------------

    async def reinitialize(
    self,
):
        """
        Refresh every bootstrap company sequentially.

        The ranking table is refreshed after EACH company,
        allowing the user to watch the research results
        populate progressively.
        """

        if self.is_reinitializing:
            return

        self.is_reinitializing = True

        self.refresh_total = len(
            AI_FACTORY_CANDIDATE_UNIVERSE
        )

        self.refresh_progress = 0

        self.logs = [
            "Starting AI Factory universe "
            "research refresh..."
        ]

        yield

        for candidate in (
            AI_FACTORY_CANDIDATE_UNIVERSE
        ):

            ticker = candidate[
                "ticker"
            ]

            self.logs.append(
                f"Researching {ticker}..."
            )

            yield

            initial_state: AIForesightState = {
                "company_ticker": ticker,
                "logs": [],
                "evidence": [],
            }

            try:

                final_state = await app_graph.ainvoke(
                    initial_state
                )

                final_state[
                    "company_ticker"
                ] = ticker

                save_research_result(
                    final_state
                )

                save_research_evidence(
                ticker,
                final_state.get(
                "evidence",
        [],
    ),
)

                self.logs.append(
                    f"✓ {ticker} research updated."
                )

            except Exception as exc:

                self.logs.append(
                    f"✗ {ticker} failed: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                )

            # ----------------------------------------------------
            # UPDATE PROGRESS
            # ----------------------------------------------------

            self.refresh_progress += 1

            # ----------------------------------------------------
            # IMPORTANT:
            # Refresh ranking after EACH company.
            # ----------------------------------------------------

            self.load_rankings()

            yield

        self.logs.append(
            "AI Factory universe refresh complete."
        )

        self.is_reinitializing = False

        yield


# ============================================================
# UI COMPONENTS
# ============================================================

def research_controls() -> rx.Component:
    """
    Search input + Run AI Research button.
    """

    return rx.hstack(

        rx.input(
            placeholder=(
                "Enter ticker "
                "(e.g. NVDA)"
            ),
            value=(
                DashboardState
                .current_ticker
            ),
            on_change=(
                DashboardState
                .set_current_ticker
            ),
            width="300px",
        ),

        rx.button(
            "Run AI Research",
            on_click=(
                DashboardState
                .run_research
            ),
            loading=(
                DashboardState
                .is_processing
            ),
            color_scheme="blue",
        ),

        width="100%",

        justify="center",

        align="center",
    )


def execution_logs() -> rx.Component:
    """
    Live agent execution console.
    """

    return rx.box(

        rx.heading(
            "Live Agent Execution",
            size="4",
            margin_bottom="2",
        ),

        rx.scroll_area(

            rx.foreach(
                DashboardState.logs,

                lambda log_entry:
                    rx.text(
                        log_entry,
                        font_family=(
                            "monospace"
                        ),
                        size="2",
                    ),
            ),

            height="300px",

            background_color="#1e1e1e",

            color="#00ff00",

            padding="4",

            border_radius="md",
        ),

        width="100%",
    )


def refresh_status() -> rx.Component:
    """
    Reinitialization progress panel.
    """

    return rx.cond(

        DashboardState
        .is_reinitializing,

        rx.vstack(

            rx.text(
                "Refreshing AI Factory "
                "research universe..."
            ),

            rx.progress(
                value=(
                    DashboardState
                    .refresh_percent
                ),
                width="100%",
            ),

            rx.text(
                DashboardState
                .refresh_progress,
                " / ",
                DashboardState
                .refresh_total,
                " companies",
            ),

            width="100%",
        ),

        rx.box(),
    )


def ranking_table() -> rx.Component:
    """
    Top 20 AI Factory Growth Ranking.
    """

    return rx.box(

        # ----------------------------------------------------
        # TABLE TITLE + REINITIALIZE BUTTON
        # ----------------------------------------------------

        rx.hstack(

            rx.heading(
                "Top 20 AI Factory "
                "Growth Ranking",
                size="6",
            ),

            rx.spacer(),

            rx.button(
                "Reinitialize",
                on_click=(
                    DashboardState
                    .reinitialize
                ),
                loading=(
                    DashboardState
                    .is_reinitializing
                ),
                variant="soft",
                color_scheme="orange",
            ),

            width="100%",

            align="center",

            margin_bottom="4",
        ),

        refresh_status(),

        # ----------------------------------------------------
        # RANKING TABLE
        # ----------------------------------------------------

        rx.table.root(

            rx.table.header(

                rx.table.row(

                    rx.table.column_header_cell(
                        "Rank"
                    ),

                    rx.table.column_header_cell(
                        "Ticker"
                    ),

                    rx.table.column_header_cell(
                        "Company"
                    ),

                    rx.table.column_header_cell(
                        "AI Factory Role"
                    ),

                    rx.table.column_header_cell(
                        "AI Exposure"
                    ),

                    rx.table.column_header_cell(
                        "Moat"
                    ),

                    rx.table.column_header_cell(
                        "Operating Margin"
                    ),

                    rx.table.column_header_cell(
                        "Margin Score"
                    ),

                    rx.table.column_header_cell(
                        "3Y AI CAGR"
                    ),

                    rx.table.column_header_cell(
                        "Risk"
                    ),

                    rx.table.column_header_cell(
                        "Status"
                    ),

                    rx.table.column_header_cell(
                        "TAFGS"
                    ),
                    rx.table.column_header_cell(
                        "Adjusted Score"
                    ),
                )
            ),

            rx.table.body(

                rx.foreach(

                    DashboardState
                    .top_companies,

                    lambda company, index:
                        rx.table.row(

                            # -----------------------------
                            # RANK
                            # -----------------------------

                            rx.table.row_header_cell(
                                index + 1
                            ),

                            # -----------------------------
                            # TICKER
                            # -----------------------------

                            rx.table.cell(

                                rx.badge(
                                    company.ticker,
                                    color_scheme="blue",
                                )
                            ),

                            # -----------------------------
                            # COMPANY
                            # -----------------------------

                            rx.table.cell(
                                company.company_name
                            ),

                            # -----------------------------
                            # INFRASTRUCTURE ROLE
                            # -----------------------------

                            rx.table.cell(
                                company
                                .primary_infrastructure_role
                            ),

                            # -----------------------------
                            # AI FACTORY EXPOSURE
                            # -----------------------------

                            rx.table.cell(

                                rx.text(
                                    company
                                    .ai_factory_exposure,
                                    "%",
                                )
                            ),

                            # -----------------------------
                            # MOAT
                            # -----------------------------

                            rx.table.cell(

                                rx.text(
                                    company
                                    .moat_score,
                                    " / 5",
                                )
                            ),

                            # -----------------------------
                            # OPERATING MARGIN
                            # -----------------------------

                            rx.table.cell(

                                rx.text(
                                    company
                                    .operating_margin,
                                    "%",
                                )
                            ),

                            # -----------------------------
                            # MARGIN SCORE
                            # -----------------------------

                            rx.table.cell(

                                rx.text(
                                    company
                                    .margin_score,
                                    " / 5",
                                )
                            ),

                            # -----------------------------
                            # 3-YEAR AI CAGR
                            # -----------------------------

                            rx.table.cell(

                                rx.text(
                                    company
                                    .forecast_cagr,
                                    "%",
                                )
                            ),

                            # -----------------------------
                            # RISK
                            # -----------------------------

                            rx.table.cell(

                                rx.badge(
                                    company
                                    .risk_level,
                                    variant="soft",
                                )
                            ),

                            rx.table.cell(
                                rx.badge(
                                    company
                                    .research_status,
                                    variant="soft",
                                )
                            ),

                            # -----------------------------
                            # TAFGS
                            # -----------------------------

                            rx.table.cell(

                                rx.text(
                                    company
                                    .tafgs_score
                                )
                            ),

                            # -----------------------------
                            # RISK ADJUSTMENT
                            # -----------------------------

                            rx.table.cell(
                                 rx.text(
                                    company
                                 .risk_adjusted_tafgs_score
                                 )
                            ),
                        ),
                )
            ),

            variant="surface",

            size="2",

            width="100%",
        ),

        width="100%",

        overflow_x="auto",
    )


# ============================================================
# MAIN DASHBOARD PAGE
# ============================================================

def index() -> rx.Component:

    return rx.container(

        rx.vstack(

            # ------------------------------------------------
            # HEADER
            # ------------------------------------------------

            rx.heading(
                "AIForesight Dashboard",
                size="8",
                margin_top="8",
            ),

            rx.text(
                "Deep Research Multi-Agent "
                "AI Factory Equity Growth "
                "Identification and Ranking",
                color="gray",
            ),

            # ------------------------------------------------
            # RESEARCH INPUT
            # ------------------------------------------------

            research_controls(),

            rx.divider(
                margin_y="4"
            ),

            # ------------------------------------------------
            # LIVE AGENT EXECUTION
            # ------------------------------------------------

            execution_logs(),

            rx.divider(
                margin_y="4"
            ),

            # ------------------------------------------------
            # TOP 20 TABLE
            # ------------------------------------------------

            ranking_table(),

            spacing="4",

            width="100%",
        ),

        max_width="1500px",

        padding_bottom="8",
    )


# ============================================================
# APPLICATION
# ============================================================

app = rx.App()

app.add_page(
    index,
    on_load=(
        DashboardState
        .initialize_dashboard
    ),
)