# aiforesightreflex/aiforesightreflex.py

from datetime import datetime, timezone
import json
import asyncio
from typing import Any

import reflex as rx
from sqlmodel import (
    delete,
    select,
)

from .graph import app_graph
from .models import (
    CompanyResearch,
    ForecastRevision,
    ResearchAgentOutput,
    ResearchEvidence,
    ResearchRun,
    ResearchSnapshot,
)  
from .state import AIForesightState
from .universe import AI_FACTORY_CANDIDATE_UNIVERSE
from .services.bootstrap_service import bootstrap_company_universe
from .services.market_service import get_segment_weight
from .services.market_map_service import summarize_market_map


_RESEARCH_TASKS: dict[int, asyncio.Task[Any]] = {}


# ============================================================
# DATABASE PERSISTENCE
# ============================================================

def save_research_result(
    result: dict[str, Any],
    research_run_id: int | None = None,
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

        if research_run_id is not None:
            existing.research_run_id = research_run_id
            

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

        existing.is_publicly_listed = bool(
            result.get("is_publicly_listed", existing.is_publicly_listed)
        )
        existing.eligibility_status = str(
            result.get("eligibility_status", existing.eligibility_status)
            or existing.eligibility_status
        )
        existing.eligibility_reason = str(
            result.get("eligibility_reason", existing.eligibility_reason) or ""
        )

        existing.primary_infrastructure_role = str(
            result.get(
                "infrastructure_role",
                existing.primary_infrastructure_role,
            )
            or existing.primary_infrastructure_role
        )

        secondary_roles = result.get(
            "secondary_infrastructure_roles",
            existing.secondary_infrastructure_roles,
        )
        existing.secondary_infrastructure_roles = (
            " | ".join(str(item) for item in secondary_roles)
            if isinstance(secondary_roles, list)
            else str(secondary_roles or "")
        )

        existing.segment_weight = float(
            result.get(
                "segment_weight",
                get_segment_weight(
                    existing.primary_infrastructure_role
                ),
            )
            or 0.0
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

        for field_name in (
            "historical_revenue",
            "historical_operating_margin",
            "historical_growth",
        ):
            if field_name in result:
                setattr(existing, field_name, json.dumps(result[field_name] or []))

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

        for field_name in (
            "base_growth_cagr",
            "upside_growth_cagr",
            "downside_growth_cagr",
        ):
            if field_name in result:
                setattr(existing, field_name, float(result[field_name] or 0.0))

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

        risk_discounts = result.get("risk_discounts", existing.risk_discounts)
        existing.risk_discounts = (
            json.dumps(risk_discounts)
            if isinstance(risk_discounts, (dict, list))
            else str(risk_discounts or "")
        )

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

        existing.report_markdown = str(
            result.get("report", existing.report_markdown) or ""
        )
        report_json = result.get("report_json")
        if report_json is not None:
            existing.report_json = (
                json.dumps(report_json)
                if isinstance(report_json, (dict, list))
                else str(report_json)
            )

        session.add(existing)
        session.commit()


def save_research_audit(
    research_run_id: int,
    ticker: str,
    node_name: str,
    node_state: dict[str, Any],
) -> None:
    """Persist an immutable node snapshot and its agent output."""

    serialized = json.dumps(node_state, default=str)
    with rx.session() as session:
        session.add(ResearchSnapshot(
            research_run_id=research_run_id,
            ticker=ticker,
            node_name=node_name,
            state_json=serialized,
        ))
        session.add(ResearchAgentOutput(
            research_run_id=research_run_id,
            ticker=ticker,
            agent_name=node_name,
            output_json=serialized,
        ))
        session.commit()


def save_cancellation_checkpoint(
    research_run_id: int,
    ticker: str,
    state: dict[str, Any],
) -> None:
    """Persist the last merged state so a cancelled run can be resumed."""

    save_research_audit(research_run_id, ticker, "cancellation_checkpoint", state)


def load_last_snapshot_state(ticker: str) -> dict[str, Any]:
    """Return the newest cancellation checkpoint for a ticker."""

    with rx.session() as session:
        snapshot = session.exec(
            select(ResearchSnapshot)
            .where(ResearchSnapshot.ticker == ticker.strip().upper())
            .where(ResearchSnapshot.node_name == "cancellation_checkpoint")
            .order_by(ResearchSnapshot.created_at.desc())
        ).first()
    if snapshot is None:
        return {}
    try:
        state = json.loads(snapshot.state_json)
    except json.JSONDecodeError:
        return {}
    return state if isinstance(state, dict) else {}


def save_forecast_revision(
    research_run_id: int,
    ticker: str,
    result: dict[str, Any],
) -> None:
    """Record this run's forecast and the previous latest forecast."""

    with rx.session() as session:
        previous = session.exec(
            select(ForecastRevision)
            .where(ForecastRevision.ticker == ticker)
            .order_by(ForecastRevision.created_at.desc())
        ).first()
        session.add(ForecastRevision(
            research_run_id=research_run_id,
            ticker=ticker,
            base_cagr=float(result.get("base_growth_cagr", result.get("forecast_cagr", 0)) or 0),
            upside_cagr=float(result.get("upside_growth_cagr", 0) or 0),
            downside_cagr=float(result.get("downside_growth_cagr", 0) or 0),
            prior_base_cagr=previous.base_cagr if previous else None,
            assumptions_json=json.dumps(result.get("forecast_inputs", {}), default=str),
            formula_version=str(result.get("forecast_formula_version", "")),
        ))
        session.commit()


def save_score_provenance(
    ticker: str,
    evidence_ids: list[int],
    result: dict[str, Any] | None = None,
) -> None:
    """Link each derived score to the evidence rows used by the run."""

    with rx.session() as session:
        company = session.exec(
            select(CompanyResearch).where(CompanyResearch.ticker == ticker)
        ).first()
        if company is None:
            return
        result = result or {}
        references = result.get("score_evidence", {})
        if not isinstance(references, dict):
            references = {}
        company.score_provenance = json.dumps({
            "ai_factory_exposure": references.get("ai_factory_exposure", evidence_ids),
            "moat_score": references.get("moat_score", evidence_ids),
            "forecast_cagr": references.get("forecast_cagr", evidence_ids),
            "risk_adjustment": references.get("risk_adjustment", evidence_ids),
            "tafgs_score": references.get("tafgs_score", evidence_ids),
        })
        company.score_inputs = json.dumps(result.get("score_inputs", {
            "ai_factory_exposure": result.get("ai_factory_exposure"),
            "moat_score": result.get("moat_score"),
            "forecast_cagr": result.get("forecast_cagr"),
            "risk_adjustment": result.get("risk_adjustment"),
        }), default=str)
        company.score_formula_version = str(
            result.get("score_formula_version", "tafgs-v1")
        )
        company.exposure_reconciliation = json.dumps(
            result.get("exposure_reconciliation", {}),
            default=str,
        )
        session.add(company)
        session.commit()


def save_research_evidence(
    ticker: str,
    evidence: list[dict[str, Any]],
    research_run_id: int | None = None,
) -> list[int]:
    """
    Store evidence for a research run without destroying prior run history.
    """

    ticker = ticker.strip().upper()

    if not ticker:
        return []

    evidence_ids: list[int] = []

    with rx.session() as session:
        if research_run_id is not None:
            session.exec(
                delete(ResearchEvidence).where(
                    ResearchEvidence.ticker == ticker,
                    ResearchEvidence.research_run_id == research_run_id,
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

                research_run_id=research_run_id,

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

                claim=str(item.get("claim", "")),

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
            session.flush()
            if record.id is not None:
                evidence_ids.append(int(record.id))

        session.commit()
    return evidence_ids


def start_research_run(ticker: str) -> int:
    """Create and return a durable run identifier before graph execution."""

    with rx.session() as session:
        run = ResearchRun(ticker=ticker.strip().upper())
        session.add(run)
        session.commit()
        session.refresh(run)
        return int(run.id)


def finish_research_run(
    research_run_id: int,
    status: str,
    error_message: str = "",
) -> None:
    """Mark a research run complete or failed."""

    with rx.session() as session:
        run = session.get(ResearchRun, research_run_id)
        if run is None:
            return
        run.status = status
        run.error_message = error_message
        run.completed_at = datetime.now(timezone.utc)
        session.add(run)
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
                .research_status == "complete",
                CompanyResearch.eligibility_status == "eligible",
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

    selected_ticker: str = ""

    selected_company: CompanyResearch | None = None

    selected_evidence: list[ResearchEvidence] = []

    market_map_summary: dict[str, Any] = {}

    force_refresh: bool = False

    cancel_requested: bool = False

    failed_refresh_tickers: list[str] = []

    active_run_id: int | None = None
    resume_requested: bool = False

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

    def set_selected_ticker(self, ticker: str) -> None:
        self.selected_ticker = ticker.strip().upper()
        with rx.session() as session:
            self.selected_company = session.exec(
                select(CompanyResearch).where(
                    CompanyResearch.ticker == self.selected_ticker
                )
            ).first()
            self.selected_evidence = session.exec(
                select(ResearchEvidence).where(
                    ResearchEvidence.ticker == self.selected_ticker
                ).order_by(ResearchEvidence.created_at.desc())
            ).all()

    def toggle_force_refresh(self) -> None:
        self.force_refresh = not self.force_refresh

    def cancel_refresh(self) -> None:
        self.cancel_requested = True
        if self.active_run_id is not None:
            task = _RESEARCH_TASKS.get(self.active_run_id)
            if task is not None and not task.done():
                task.cancel()

    def resume_research(self):
        self.resume_requested = True
        return self.run_research()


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
        with rx.session() as session:
            companies = session.exec(select(CompanyResearch)).all()
            self.market_map_summary = summarize_market_map([
                {
                    "primary_infrastructure_role": company.primary_infrastructure_role,
                    "secondary_infrastructure_roles": company.secondary_infrastructure_roles,
                    "ai_factory_exposure": company.ai_factory_exposure,
                }
                for company in companies
            ])

        if inserted > 0:

            self.logs = [
                f"Initialized {inserted} "
                "AI Factory candidate companies."
            ]

    @rx.var
    def market_map_text(self) -> str:
        if not self.market_map_summary:
            return "Market map pending."
        return (
            f"Segments covered: {sum(1 for count in self.market_map_summary.get('coverage', {}).values() if count > 0)} / "
            f"{self.market_map_summary.get('segment_count', 0)}; "
            f"weighted exposure: {self.market_map_summary.get('total_weighted_exposure', 0)}%; "
            f"gaps: {', '.join(self.market_map_summary.get('supply_chain_gaps', [])) or 'none'}."
        )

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
                    CompanyResearch.research_status == "complete",
                    CompanyResearch.eligibility_status == "eligible",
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

        research_run_id = start_research_run(ticker)

        yield

        initial_state: AIForesightState = {
            "company_ticker": ticker,
            "logs": [],
            "evidence": [],
            "force_refresh": self.force_refresh,
        }

        if self.resume_requested:
            resumed = load_last_snapshot_state(ticker)
            if resumed:
                initial_state.update(resumed)
            self.resume_requested = False

        # Important:
        # This must exist BEFORE streaming graph output.
        final_state: dict[str, Any] = {
            "company_ticker": ticker,
        }

        self.active_run_id = research_run_id
        _RESEARCH_TASKS[research_run_id] = asyncio.current_task()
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

                    save_research_audit(
                        research_run_id,
                        ticker,
                        node_name,
                        node_state,
                    )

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
                final_state,
                research_run_id,
            )

            evidence_ids = save_research_evidence(
            ticker,
            final_state.get(
              "evidence",
             [],
            ),
            research_run_id,
        )

            save_forecast_revision(research_run_id, ticker, final_state)
            save_score_provenance(ticker, evidence_ids, final_state)

            finish_research_run(
                research_run_id,
                "completed",
            )

            recompute_ranks()

            self.load_rankings()

            self.logs.append(
                f"✓ {ticker} research updated."
            )

        except asyncio.CancelledError:
            save_cancellation_checkpoint(research_run_id, ticker, final_state)
            finish_research_run(research_run_id, "cancelled", "Cancelled by user.")
            self.logs.append("Research cancelled; completed audit records were retained.")

        except Exception as exc:

            finish_research_run(
                research_run_id,
                "failed",
                f"{type(exc).__name__}: {exc}",
            )

            self.logs.append(
                "[ERROR] Research failed: "
                f"{type(exc).__name__}: "
                f"{exc}"
            )

        finally:

            self.is_processing = False
            _RESEARCH_TASKS.pop(research_run_id, None)
            self.active_run_id = None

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
        self.cancel_requested = False
        self.failed_refresh_tickers = []

        self.logs = [
            "Starting AI Factory universe "
            "research refresh..."
        ]

        yield

        for candidate in (
            AI_FACTORY_CANDIDATE_UNIVERSE
        ):

            if self.cancel_requested:
                self.logs.append("Refresh cancelled; completed results were retained.")
                break

            ticker = candidate[
                "ticker"
            ]

            research_run_id = start_research_run(ticker)

            self.logs.append(
                f"Researching {ticker}..."
            )

            yield

            initial_state: AIForesightState = {
                "company_ticker": ticker,
                "logs": [],
                "evidence": [],
                "force_refresh": self.force_refresh,
            }

            try:

                self.active_run_id = research_run_id
                _RESEARCH_TASKS[research_run_id] = asyncio.current_task()
                final_state: dict[str, Any] = {"company_ticker": ticker}
                async for output in app_graph.astream(initial_state):
                    for node_name, node_state in output.items():
                        if not isinstance(node_state, dict):
                            continue
                        save_research_audit(
                            research_run_id,
                            ticker,
                            node_name,
                            node_state,
                        )
                        final_state.update(node_state)

                final_state[
                    "company_ticker"
                ] = ticker

                save_research_audit(
                    research_run_id,
                    ticker,
                    "refresh_final",
                    final_state,
                )

                save_research_result(
                    final_state,
                    research_run_id,
                )

                evidence_ids = save_research_evidence(
                ticker,
                final_state.get(
                "evidence",
        [],
    ),
                research_run_id,
)

                save_forecast_revision(research_run_id, ticker, final_state)
                save_score_provenance(ticker, evidence_ids, final_state)

                finish_research_run(research_run_id, "completed")

                self.logs.append(
                    f"✓ {ticker} research updated."
                )

            except asyncio.CancelledError:
                save_cancellation_checkpoint(research_run_id, ticker, final_state)
                finish_research_run(
                    research_run_id,
                    "cancelled",
                    "Cancelled by user.",
                )
                self.logs.append(
                    f"Research cancelled for {ticker}; retained completed results."
                )
                break

            except Exception as exc:

                finish_research_run(
                    research_run_id,
                    "failed",
                    f"{type(exc).__name__}: {exc}",
                )
                self.failed_refresh_tickers.append(ticker)

                self.logs.append(
                    f"✗ {ticker} failed: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                )

            finally:
                _RESEARCH_TASKS.pop(research_run_id, None)
                self.active_run_id = None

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

        recompute_ranks()

        self.is_reinitializing = False

        yield

    async def retry_failed_refresh(self):
        failed = list(self.failed_refresh_tickers)
        self.failed_refresh_tickers = []
        for ticker in failed:
            self.current_ticker = ticker
            async for _ in self.run_research():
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

        rx.checkbox(
            "Force refresh evidence",
            checked=DashboardState.force_refresh,
            on_change=lambda _: DashboardState.toggle_force_refresh,
        ),

        width="100%",

        justify="center",

        align="center",
    )


def company_detail() -> rx.Component:
    return rx.cond(
        DashboardState.selected_company,
        rx.box(
            rx.heading("Company Profile", size="5"),
            rx.text(
                DashboardState.selected_company.company_name,
                " (",
                DashboardState.selected_company.ticker,
                ")",
            ),
            rx.text(
                "Role: ", DashboardState.selected_company.primary_infrastructure_role,
                " | Exchange: ", DashboardState.selected_company.exchange,
                " | Country: ", DashboardState.selected_company.country,
            ),
            rx.text(
                "TAFGS: ", DashboardState.selected_company.tafgs_score,
                " | Risk-adjusted: ", DashboardState.selected_company.risk_adjusted_tafgs_score,
            ),
            rx.text(
                "Scenarios: base ", DashboardState.selected_company.base_growth_cagr,
                "%, upside ", DashboardState.selected_company.upside_growth_cagr,
                "%, downside ", DashboardState.selected_company.downside_growth_cagr, "%",
            ),
            rx.text("Risk discounts: ", DashboardState.selected_company.risk_discounts),
            rx.heading("Evidence", size="4", margin_top="3"),
            rx.foreach(
                DashboardState.selected_evidence,
                lambda evidence: rx.box(
                    rx.text(evidence.claim),
                    rx.text(evidence.excerpt),
                    rx.link(
                        rx.cond(
                            evidence.source_title,
                            evidence.source_title,
                            evidence.source_url,
                        ),
                        href=evidence.source_url,
                    ),
                    rx.text("Freshness: ", evidence.source_date),
                    padding="2",
                ),
            ),
            rx.heading("Research Report", size="4", margin_top="3"),
            rx.markdown(DashboardState.selected_company.report_markdown),
            width="100%",
            padding="4",
            border="1px solid #d1d5db",
        ),
        rx.box(),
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

            rx.button(
                "Cancel refresh",
                on_click=DashboardState.cancel_refresh,
            ),

            rx.cond(
                DashboardState.failed_refresh_tickers.length() > 0,
                rx.button(
                    "Retry failed",
                    on_click=DashboardState.retry_failed_refresh,
                ),
                rx.box(),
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

                               on_click=DashboardState.set_selected_ticker(company.ticker),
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

            rx.text(DashboardState.market_map_text),

            company_detail(),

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