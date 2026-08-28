# aiforesightreflex/graph.py

from langgraph.graph import (
    END,
    StateGraph,
)

from .agents import (
    ai_factory_exposure_agent,
    company_ingestion_agent,
    evidence_retrieval_agent,
    growth_forecast_agent,
    margin_analysis_agent,
    market_mapping_agent,
    moat_analysis_agent,
    ranking_agent,
    report_agent,
    risk_adjustment_agent,
    validation_agent,
)

from .state import (
    AIForesightState,
)


# ============================================================
# GRAPH
# ============================================================

workflow = StateGraph(
    AIForesightState
)


# ============================================================
# NODES
# ============================================================

workflow.add_node(
    "market_mapping",
    market_mapping_agent,
)

workflow.add_node(
    "company_ingestion",
    company_ingestion_agent,
)

workflow.add_node(
    "margin_analysis",
    margin_analysis_agent,
)

workflow.add_node(
    "evidence_retrieval",
    evidence_retrieval_agent,
)

workflow.add_node(
    "ai_factory_exposure",
    ai_factory_exposure_agent,
)

workflow.add_node(
    "moat_analysis",
    moat_analysis_agent,
)

workflow.add_node(
    "growth_forecast",
    growth_forecast_agent,
)

workflow.add_node(
    "risk_adjustment",
    risk_adjustment_agent,
)

workflow.add_node(
    "ranking",
    ranking_agent,
)

workflow.add_node(
    "validator",
    validation_agent,
)

workflow.add_node(
    "report",
    report_agent,
)


# ============================================================
# ENTRY
# ============================================================

workflow.set_entry_point(
    "market_mapping"
)


# ============================================================
# PIPELINE
# ============================================================

workflow.add_edge(
    "market_mapping",
    "company_ingestion",
)

# Margin is deterministic and only needs financial data.
workflow.add_edge(
    "company_ingestion",
    "margin_analysis",
)

# Research/evidence begins after deterministic financial work.
workflow.add_edge(
    "margin_analysis",
    "evidence_retrieval",
)

workflow.add_edge(
    "evidence_retrieval",
    "ai_factory_exposure",
)

workflow.add_edge(
    "ai_factory_exposure",
    "moat_analysis",
)

workflow.add_edge(
    "moat_analysis",
    "growth_forecast",
)

workflow.add_edge(
    "growth_forecast",
    "risk_adjustment",
)

workflow.add_edge(
    "risk_adjustment",
    "ranking",
)

workflow.add_edge(
    "ranking",
    "validator",
)

workflow.add_edge(
    "validator",
    "report",
)

workflow.add_edge(
    "report",
    END,
)


# ============================================================
# COMPILE
# ============================================================

app_graph = workflow.compile()