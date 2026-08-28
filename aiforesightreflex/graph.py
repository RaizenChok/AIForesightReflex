from langgraph.graph import (
    END,
    StateGraph,
)

from .agents import (
    market_mapping_agent,
    company_ingestion_agent,
    margin_analysis_agent,
    moat_analysis_agent,
    validation_agent,
)

from .state import AIForesightState


def route_after_validation(
    state: AIForesightState,
) -> str:

    if (
        state.get(
            "validation_status"
        )
        == "PASS"
    ):
        return "complete"

    return "retry_moat"


workflow = StateGraph(
    AIForesightState
)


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
    "moat_analysis",
    moat_analysis_agent,
)

workflow.add_node(
    "validator",
    validation_agent,
)


workflow.set_entry_point(
    "market_mapping"
)


workflow.add_edge(
    "market_mapping",
    "company_ingestion",
)

workflow.add_edge(
    "company_ingestion",
    "margin_analysis",
)

workflow.add_edge(
    "margin_analysis",
    "moat_analysis",
)

workflow.add_edge(
    "moat_analysis",
    "validator",
)


workflow.add_conditional_edges(
    "validator",
    route_after_validation,
    {
        "complete": END,
        "retry_moat":
            "moat_analysis",
    },
)


app_graph = workflow.compile()