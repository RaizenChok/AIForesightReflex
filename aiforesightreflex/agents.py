# aiforesightreflex/agents.py

import re
from typing import Any

from .llm_config import (
    gemini_research,
    groq_qualitative,
    openai_validator,
)

from .state import AIForesightState

from .services.financial_service import (
    get_company_financials,
)

from .services.market_service import (
    get_ai_factory_segments,
)

from .scoring.tafgs import (
    calculate_margin_score,
)


# ============================================================
# PROMPTS
# ============================================================

COMPANY_CLASSIFICATION_PROMPT = """
You are the Company Ingestion Agent for an AI Factory
infrastructure equity research system.

Company:
{company_name}

Ticker:
{ticker}

Industry:
{industry}

Sector:
{sector}

Business Description:
{business_summary}

Determine the company's PRIMARY role in the AI Factory
infrastructure ecosystem.

You MUST choose exactly one of:

Compute
Networking
Power Infrastructure
Cooling
Engineering & Construction
Not Eligible

Return ONLY the category name.
"""


MOAT_PROMPT = """
You are the Moat Analysis Agent for an AI Factory equity
research system.

Company:
{company_name}

Ticker:
{company_ticker}

AI Factory Role:
{infrastructure_role}

Business Description:
{business_summary}

Evaluate defensibility specifically within the company's
AI Factory infrastructure contribution.

Consider:

1. Architectural or technology lock-in
2. Ecosystem dominance
3. Switching costs
4. Standard-setting influence
5. Supply-chain scarcity
6. Bottleneck importance

Return ONLY one integer from 0 to 5.

0 = No moat
1 = Very weak
2 = Weak
3 = Moderate
4 = Strong
5 = Exceptional
"""


VALIDATION_PROMPT = """
You are the Verification Agent for an AI Factory equity
research system.

Company ticker:
{company_ticker}

Proposed moat score:
{moat_score}

Check whether the proposed score is a valid integer
between 0 and 5.

Return exactly:

PASS

or:

FAIL: <brief explanation>
"""


# ============================================================
# HELPERS
# ============================================================

def _response_text(response: Any) -> str:
    """Convert LangChain response content to plain text."""

    content = getattr(response, "content", response)

    if isinstance(content, str):
        return content

    return str(content)


def _extract_integer(text: str) -> int:
    """Extract a valid moat score from 0 to 5."""

    match = re.search(
        r"\b([0-5])\b",
        text.strip(),
    )

    if not match:
        raise ValueError(
            f"Invalid moat score returned by model: {text!r}"
        )

    return int(match.group(1))


def _normalize_role(text: str) -> str:
    """
    Normalize model output into one of the official
    AI Factory infrastructure roles.
    """

    cleaned = text.strip().lower()

    roles = {
        "compute": "Compute",
        "networking": "Networking",
        "power infrastructure": "Power Infrastructure",
        "cooling": "Cooling",
        "engineering & construction":
            "Engineering & Construction",
        "engineering and construction":
            "Engineering & Construction",
        "not eligible": "Not Eligible",
    }

    for key, value in roles.items():
        if key in cleaned:
            return value

    return "Not Eligible"


# ============================================================
# MARKET MAPPING AGENT
# ============================================================

async def market_mapping_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    segments = get_ai_factory_segments()

    evidence = list(
        state.get("evidence", [])
    )

    evidence.append(
        {
            "type": "market_map",
            "segments": list(
                segments.keys()
            ),
        }
    )

    return {
        "evidence": evidence,
        "logs": [
            "[Market Mapping Agent] "
            "Loaded AI Factory infrastructure map."
        ],
    }


# ============================================================
# COMPANY INGESTION AGENT
# ============================================================

async def company_ingestion_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    ticker = state["company_ticker"]

    try:
        financials = get_company_financials(
            ticker
        )

    except Exception as exc:
        return {
            "validation_status": "FAIL",
            "validation_feedback": str(exc),
            "logs": [
                "[Company Ingestion Agent] "
                f"Unable to retrieve {ticker}: {exc}"
            ],
        }

    classification_prompt = (
        COMPANY_CLASSIFICATION_PROMPT.format(
            company_name=financials[
                "company_name"
            ],
            ticker=ticker,
            industry=financials.get(
                "industry",
                "",
            ),
            sector=financials.get(
                "sector",
                "",
            ),
            business_summary=financials.get(
                "business_summary",
                "",
            ),
        )
    )

    response = await gemini_research.ainvoke(
        classification_prompt
    )

    infrastructure_role = _normalize_role(
        _response_text(response)
    )

    return {
        "company_name":
            financials["company_name"],

        "exchange":
            financials.get("exchange", ""),

        "country":
            financials.get("country", ""),

        "industry":
            financials.get("industry", ""),

        "sector":
            financials.get("sector", ""),

        "business_summary":
            financials.get(
                "business_summary",
                "",
            ),

        "infrastructure_role":
            infrastructure_role,

        "revenue":
            financials.get("revenue", 0.0),

        "operating_income":
            financials.get(
                "operating_income",
                0.0,
            ),

        "operating_margin":
            financials.get(
                "operating_margin",
                0.0,
            ),

        "logs": [
            "[Company Ingestion Agent] "
            f"{financials['company_name']} "
            f"({ticker}) classified as "
            f"{infrastructure_role}."
        ],
    }


# ============================================================
# MARGIN ANALYSIS AGENT
# ============================================================

async def margin_analysis_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    operating_margin = float(
        state.get(
            "operating_margin",
            0.0,
        )
        or 0.0
    )

    score = calculate_margin_score(
        operating_margin
    )

    return {
        "margin_score": score,
        "logs": [
            "[Margin Analysis Agent] "
            f"Operating margin "
            f"{operating_margin:.2f}% "
            f"→ Margin Score {score}/5."
        ],
    }


# ============================================================
# MOAT ANALYSIS AGENT
# ============================================================

async def moat_analysis_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    ticker = state["company_ticker"]

    feedback = state.get(
        "validation_feedback",
        "",
    )

    feedback_context = ""

    if (
        feedback
        and feedback != "PASS"
    ):
        feedback_context = (
            "\n\nPrevious validator feedback:\n"
            f"{feedback}\n"
            "Correct the previous response."
        )

    prompt = (
        MOAT_PROMPT.format(
            company_name=state.get(
                "company_name",
                ticker,
            ),
            company_ticker=ticker,
            infrastructure_role=state.get(
                "infrastructure_role",
                "Unknown",
            ),
            business_summary=state.get(
                "business_summary",
                "",
            ),
        )
        + feedback_context
    )

    response = await groq_qualitative.ainvoke(
        prompt
    )

    response_text = _response_text(
        response
    )

    score = _extract_integer(
        response_text
    )

    return {
        "moat_score": score,
        "validation_status": "pending",

        "logs": [
            "[Moat Analysis Agent / Groq] "
            f"{ticker} moat score: "
            f"{score}/5."
        ],
    }


# ============================================================
# VALIDATION AGENT
# ============================================================

async def validation_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    ticker = state["company_ticker"]

    moat_score = state.get(
        "moat_score"
    )

    if moat_score is None:
        return {
            "validation_status": "FAIL",

            "validation_feedback":
                "Moat score is missing.",

            "logs": [
                "[Validator / OpenAI] "
                "Moat score missing."
            ],
        }

    prompt = VALIDATION_PROMPT.format(
        company_ticker=ticker,
        moat_score=moat_score,
    )

    response = await openai_validator.ainvoke(
        prompt
    )

    response_text = _response_text(
        response
    ).strip()

    if response_text.upper().startswith(
        "PASS"
    ):
        return {
            "validation_status": "PASS",
            "validation_feedback": "PASS",

            "logs": [
                "[Validator / OpenAI] "
                "Validation passed."
            ],
        }

    return {
        "validation_status": "FAIL",

        "validation_feedback":
            response_text,

        "logs": [
            "[Validator / OpenAI] "
            "Validation failed. "
            "Retrying Moat Analysis Agent."
        ],
    }