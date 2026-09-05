# aiforesightreflex/agents.py
import asyncio
import json
import re
from typing import Any
from urllib import response

from .llm_config import (
    ENABLE_LLM_VALIDATOR,
    growth_llm,
    qualitative_llm,
    report_llm,
    research_llm,
    validator_llm,
)

from .universe import (
    get_bootstrap_candidate,
)

from .scoring.tafgs import (
    apply_risk_adjustment,
    calculate_margin_score,
    calculate_tafgs,
    calculate_risk_adjustment,
    normalize_risk_adjustment,
)

from .services.financial_service import (
    build_forecast_scenarios,
    get_company_financials,
)

from .services.market_service import (
    get_ai_factory_segments,
)

from .state import AIForesightState

from .services.evidence_service import (
    collect_company_evidence,
    format_evidence_for_prompt,
)
from .services.eligibility_service import validate_public_company
from aiforesightreflex import state
# ============================================================
# PROMPTS
# ============================================================

COMPANY_CLASSIFICATION_PROMPT = """
You are the Company Ingestion Agent for AIForesight.

Company:
{company_name}

Ticker:
{ticker}

Industry:
{industry}

Sector:
{sector}

Business description:
{business_summary}

Determine the company's PRIMARY role in the AI Factory
infrastructure ecosystem.

Choose exactly one:

Compute
Networking
Power Infrastructure
Cooling
Engineering & Construction
Not Eligible

Return ONLY the category.
"""


EXPOSURE_PROMPT = """
You are analyzing AI Factory revenue exposure.

Company:
{company_name}

Ticker:
{ticker}

AI Factory Role:
{role}

Industry:
{industry}

Business description:
{business_summary}

Estimate what percentage of the company's total revenue is
meaningfully exposed to AI Factory / hyperscale data-center
infrastructure demand.

Do NOT interpret general software AI exposure as AI Factory
infrastructure exposure.

Consider the company's role in:
- compute and AI servers
- networking and optical infrastructure
- data-center power
- data-center cooling
- engineering and construction

IMPORTANT OUTPUT RULES:

Return ONLY a valid JSON object.

Do not return markdown.
Do not return a code block.
Do not return introductory text.
Do not return safety commentary.
Do not include any text before or after the JSON object.

Primary-source evidence:

{evidence_context}

Base your estimate primarily on the evidence above.
If evidence is weak or absent, lower confidence accordingly.
Do not claim that an estimate is company-reported unless the
evidence explicitly states it.

Return JSON only:

{{
    "exposure_percent": 0.0,
    "confidence": 0.0,
    "rationale": "brief explanation"
}}

exposure_percent must be between 0 and 100.
confidence must be between 0 and 1.
"""


MOAT_PROMPT = """
You are the Moat Analysis Agent for AIForesight.

Company:
{company_name}

Ticker:
{ticker}

AI Factory Role:
{role}

Business description:
{business_summary}

Retrieved evidence:
{evidence_context}

Evaluate defensibility specifically within AI Factory
infrastructure.

Consider:

1. Architectural lock-in
2. Ecosystem dominance
3. Switching costs
4. Standard-setting influence
5. Supply-chain scarcity
6. Bottleneck position

IMPORTANT OUTPUT RULES:

Return ONLY a valid JSON object.

Do not return markdown.
Do not return a code block.
Do not return safety commentary.
Do not return introductory text.
Do not explain the JSON outside the JSON object.

The exact JSON schema is:

{{
    "score": 0,
    "narrative": "brief moat explanation"
}}

score must be an INTEGER from 0 to 5.

Example valid response:

{{
    "score": 4,
    "narrative": "The company has strong switching costs and ecosystem positioning."
}}
"""

GROWTH_PROMPT = """
You are the Growth Forecast Agent for AIForesight.

Company:
{company_name}

Ticker:
{ticker}

AI Factory Role:
{role}

Estimated AI Factory revenue exposure:
{exposure}%

Current company revenue growth:
{revenue_growth}%

Historical financial trends:
{financial_trends}

Current earnings growth:
{earnings_growth}%

Operating margin:
{operating_margin}%

Recent news titles:
{recent_news}

Business description:
{business_summary}

Estimate the company's AI-Factory-driven 3-year CAGR.

Focus on the next three years and consider:
- AI Factory capital expenditure exposure
- hyperscaler demand
- sovereign AI build-outs
- order/backlog direction when inferable
- networking/product transitions
- AI server demand
- liquid cooling
- power infrastructure demand
- construction capacity

Do not forecast the stock price.

IMPORTANT OUTPUT RULES:

Return ONLY a valid JSON object.

Do not return markdown.
Do not return a code block.
Do not return introductory text.
Do not return safety commentary.
Do not include any text before or after the JSON object.

Research evidence:

{evidence_context}

Use this evidence when evaluating:
- backlog
- hyperscaler demand
- AI infrastructure orders
- product cycles
- capacity expansion
- power/cooling demand
- construction demand

Return JSON only:

{{
    "forecast_cagr": 0.0,
    "confidence": 0.0,
    "catalysts": [
        "catalyst 1",
        "catalyst 2"
    ]
}}

forecast_cagr is percentage points per year.
confidence must be between 0 and 1.
"""


RISK_PROMPT = """
You are the Risk Adjustment Agent for AIForesight.

Company:
{company_name}

Ticker:
{ticker}

AI Factory Role:
{role}

AI Factory Exposure:
{exposure}%

Moat Score:
{moat}/5

Operating Margin:
{operating_margin}%

Margin Score:
{margin_score}/5

Forecast AI CAGR:
{forecast_cagr}%

Evaluate:
- customer concentration
- cyclicality
- competitive pressure
- execution risk
- supply-chain risk
- technology transition risk
- capacity constraints

IMPORTANT OUTPUT RULES:

Return ONLY a valid JSON object.

Do not return markdown.
Do not return a code block.
Do not return introductory text.
Do not return safety commentary.
Do not include any text before or after the JSON object.

Evidence:

{evidence_context}

Use this evidence when determining:
- customer concentration
- cyclicality
- execution risk
- competition
- supply constraints
- technology transition risk

Return JSON only:

{{
    "risk_level": "Low",
    "risk_adjustment": 0.90,
    "risk_factors": [
        "risk 1",
        "risk 2"
    ]
}}

risk_level must be one of:
Low
Moderate
High

risk_adjustment must be between 0.50 and 1.00.

1.00 means no discount.
0.50 means a severe 50% discount.
"""


VALIDATION_PROMPT = """
You are the final Verification Agent for AIForesight.

Review this research result:

Ticker: {ticker}
Role: {role}
Exposure: {exposure}%
Moat: {moat}/5
Margin: {margin}%
Margin Score: {margin_score}/5
Forecast CAGR: {forecast_cagr}%
Risk: {risk_level}
Risk Adjustment: {risk_adjustment}
Raw TAFGS: {tafgs}
Risk-Adjusted TAFGS: {adjusted}

Check for obvious internal inconsistencies.

Return exactly:

PASS

or

FAIL: <brief explanation>
"""


REPORT_PROMPT = """
You are the Report Agent for AIForesight.

Prepare a concise investor-research summary.

Company:
{company_name} ({ticker})

AI Factory Role:
{role}

AI Factory Exposure:
{exposure}%

Exposure rationale:
{exposure_rationale}

Moat:
{moat}/5

Moat analysis:
{moat_narrative}

Operating Margin:
{operating_margin}%

Margin Score:
{margin_score}/5

Forecast AI CAGR:
{forecast_cagr}%

Growth Catalysts:
{growth_catalysts}

Risk:
{risk_level}

Risk Factors:
{risk_factors}

TAFGS:
{tafgs}

Risk-Adjusted TAFGS:
{adjusted}

Write a short professional research summary.
Do not provide investment advice or a buy/sell recommendation.
"""


# ============================================================
# HELPERS
# ============================================================

def _response_text(
    response: Any,
) -> str:

    content = getattr(
        response,
        "content",
        response,
    )

    if isinstance(
        content,
        str,
    ):
        return content

    if isinstance(
        content,
        list,
    ):

        parts: list[str] = []

        for block in content:

            if isinstance(
                block,
                dict,
            ):

                text = block.get(
                    "text"
                )

                if text:
                    parts.append(
                        str(text)
                    )

            else:

                text = getattr(
                    block,
                    "text",
                    None,
                )

                if text:
                    parts.append(
                        str(text)
                    )

        if parts:
            return "\n".join(
                parts
            )

    return str(
        content
    )


def _extract_json(
    response: Any,
) -> dict[str, Any]:
    """
    Extract JSON from responses produced by different providers.

    Supports:
    - direct dict content
    - plain JSON
    - markdown JSON blocks
    - JSON surrounded by commentary
    - LangChain multi-block response content

    Raises ValueError if valid JSON cannot be found.
    """

    # ========================================================
    # GET RAW CONTENT
    # ========================================================

    content = getattr(
        response,
        "content",
        response,
    )

    # --------------------------------------------------------
    # PROVIDER ALREADY RETURNED A DICTIONARY
    # --------------------------------------------------------

    if isinstance(
        content,
        dict,
    ):

        return content

    # --------------------------------------------------------
    # MULTI-BLOCK LANGCHAIN CONTENT
    # --------------------------------------------------------

    if isinstance(
        content,
        list,
    ):

        text_parts: list[str] = []

        for block in content:

            if isinstance(
                block,
                dict,
            ):

                # Some providers may return an already
                # structured JSON object.
                possible_json = block.get(
                    "json"
                )

                if isinstance(
                    possible_json,
                    dict,
                ):

                    return possible_json

                text = block.get(
                    "text"
                )

                if text:

                    text_parts.append(
                        str(text)
                    )

            else:

                text = getattr(
                    block,
                    "text",
                    None,
                )

                if text:

                    text_parts.append(
                        str(text)
                    )

        text = "\n".join(
            text_parts
        ).strip()

    else:

        text = str(
            content
        ).strip()

    # ========================================================
    # EMPTY RESPONSE
    # ========================================================

    if not text:

        raise ValueError(
            "Model returned an empty response."
        )

    # ========================================================
    # REMOVE MARKDOWN CODE FENCES
    # ========================================================

    text = re.sub(
        r"```json\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"```\s*",
        "",
        text,
    )

    # ========================================================
    # REMOVE COMMON THINKING TAGS FROM LOCAL MODELS
    # ========================================================

    text = re.sub(
        r"<think>.*?</think>",
        "",
        text,
        flags=(
            re.IGNORECASE
            | re.DOTALL
        ),
    ).strip()

    # ========================================================
    # FIRST TRY: ENTIRE RESPONSE IS JSON
    # ========================================================

    try:

        parsed = json.loads(
            text
        )

        if isinstance(
            parsed,
            dict,
        ):

            return parsed

    except json.JSONDecodeError:
        pass

    # ========================================================
    # SECOND TRY: FIND JSON OBJECT INSIDE RESPONSE
    # ========================================================

    start = text.find(
        "{"
    )

    end = text.rfind(
        "}"
    )

    if (
        start != -1
        and end != -1
        and end > start
    ):

        json_text = text[
            start:end + 1
        ]

        try:

            parsed = json.loads(
                json_text
            )

            if isinstance(
                parsed,
                dict,
            ):

                return parsed

        except json.JSONDecodeError as exc:

            raise ValueError(
                "Model returned JSON-like content "
                "but it was invalid JSON. "
                f"Response: {text[:500]}"
            ) from exc

    # ========================================================
    # NO JSON FOUND
    # ========================================================

    raise ValueError(
        "Model did not return JSON: "
        f"{text[:500]}"
    )


def _clamp(
    value: Any,
    minimum: float,
    maximum: float,
) -> float:

    numeric = float(
        value
    )

    return max(
        minimum,
        min(
            maximum,
            numeric,
        ),
    )


def _normalize_role(
    text: str,
) -> str:

    cleaned = (
        text
        .strip()
        .lower()
    )

    roles = {
        "compute":
            "Compute",

        "networking":
            "Networking",

        "power infrastructure":
            "Power Infrastructure",

        "cooling":
            "Cooling",

        "engineering & construction":
            "Engineering & Construction",

        "engineering and construction":
            "Engineering & Construction",

        "not eligible":
            "Not Eligible",
    }

    for key, role in (
        roles.items()
    ):

        if key in cleaned:
            return role

    return "Not Eligible"


# ============================================================
# 1. MARKET MAPPING AGENT
# ============================================================

async def market_mapping_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    segments = (
        get_ai_factory_segments()
    )

    evidence = list(
        state.get(
            "evidence",
            [],
        )
    )

    evidence.append(
        {
            "type":
                "market_map",

            "segments":
                list(
                    segments.keys()
                ),
        }
    )

    return {
        "evidence":
            evidence,

        "logs": [
            "[Market Mapping Agent] "
            "AI Factory value-chain map loaded."
        ],
    }


# ============================================================
# 2. COMPANY INGESTION AGENT
# ============================================================

async def company_ingestion_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    ticker = (
        state[
            "company_ticker"
        ]
        .strip()
        .upper()
    )

    # --------------------------------------------------------
    # FINANCIAL DATA
    # --------------------------------------------------------

    try:

        financials = (
            await asyncio.to_thread(
                get_company_financials,
                ticker,
            )
        )

    except Exception as exc:

        return {

            "validation_status":
                "FAIL",

            "validation_feedback":
                str(exc),

            "logs": [
                "[Company Ingestion Agent] "
                f"Financial retrieval failed "
                f"for {ticker}: {exc}"
            ],
        }

    eligible, eligibility_reason = validate_public_company({
        "ticker": ticker,
        "exchange": financials.get("exchange", ""),
        "country": financials.get("country", ""),
        "is_publicly_listed": bool(
            financials.get("exchange") and financials.get("country")
        ),
    })

    # --------------------------------------------------------
    # CHECK BOOTSTRAP UNIVERSE FIRST
    # --------------------------------------------------------

    bootstrap_candidate = (
        get_bootstrap_candidate(
            ticker
        )
    )

    if (
        bootstrap_candidate
        is not None
    ):

        infrastructure_role = str(
            bootstrap_candidate[
                "role"
            ]
        )

        role_source = (
            "bootstrap taxonomy"
        )

    else:

        # ----------------------------------------------------
        # MANUALLY ENTERED / UNKNOWN TICKER
        # ----------------------------------------------------

        prompt = (
            COMPANY_CLASSIFICATION_PROMPT
            .format(

                company_name=financials.get(
                    "company_name",
                    ticker,
                ),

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

        classification_response = (
            await research_llm
            .ainvoke(
                prompt
            )
        )

        infrastructure_role = (
            _normalize_role(
                _response_text(
                    classification_response
                )
            )
        )

        role_source = (
            "research LLM"
        )

    return {

        "company_name":
            financials.get(
                "company_name",
                ticker,
            ),

        "exchange":
            financials.get(
                "exchange",
                "",
            ),

        "country":
            financials.get(
                "country",
                "",
            ),

        "is_publicly_listed": eligible,

        "eligibility_status": (
            "eligible" if eligible else "ineligible"
        ),

        "eligibility_reason": (
            eligibility_reason
        ),

        "industry":
            financials.get(
                "industry",
                "",
            ),

        "sector":
            financials.get(
                "sector",
                "",
            ),

        "business_summary":
            financials.get(
                "business_summary",
                "",
            ),

        "infrastructure_role":
            infrastructure_role,

        "revenue":
            financials.get(
                "revenue",
                0.0,
            ),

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

        "historical_revenue": financials.get("historical_revenue", []),
        "historical_operating_margin": financials.get("historical_operating_margin", []),
        "historical_growth": financials.get("historical_growth", []),
        "financial_trends": financials.get("financial_trends", {}),
        "financial_model_version": financials.get("financial_model_version", ""),

        "revenue_growth":
            financials.get(
                "revenue_growth",
                0.0,
            ),

        "earnings_growth":
            financials.get(
                "earnings_growth",
                0.0,
            ),

        "recent_news_titles":
            financials.get(
                "recent_news_titles",
                [],
            ),

        "logs": [
            "[Company Ingestion Agent] "
            f"{financials.get('company_name', ticker)} "
            f"({ticker}) → "
            f"{infrastructure_role} "
            f"[{role_source}]."
        ],
    }


# ============================================================
# EVIDENCE RETRIEVAL AGENT
# ============================================================

async def evidence_retrieval_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    ticker = state[
        "company_ticker"
    ]

    company_name = state.get(
        "company_name",
        ticker,
    )

    role = state.get(
        "infrastructure_role",
        "",
    )

    existing_evidence = list(
        state.get(
            "evidence",
            [],
        )
    )

    try:

        source_evidence = (
            await asyncio.to_thread(
                collect_company_evidence,
                ticker,
                company_name,
                role,
                state.get("force_refresh", False),
            )
        )

    except Exception as exc:

        # IMPORTANT:
        # Evidence failure does not abort research.
        return {

            "evidence":
                existing_evidence,

            "source_count":
                0,

            "logs": [
                "[Evidence Retrieval Agent] "
                f"WARNING: evidence unavailable "
                f"for {ticker}: {exc}. "
                "Continuing research with "
                "available company data."
            ],
        }

    existing_evidence.extend(
        source_evidence
    )

    source_count = sum(
        1
        for item in source_evidence
        if (
            item.get("type")
            == "source_evidence"
        )
    )

    return {

        "evidence":
            existing_evidence,

        "source_count":
            source_count,

        "logs": [
            "[Evidence Retrieval Agent] "
            f"{ticker}: collected "
            f"{source_count} sources."
        ],
    }

# ============================================================
# 4. AI FACTORY EXPOSURE RESEARCH
# ============================================================

async def ai_factory_exposure_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    evidence_context = (
    format_evidence_for_prompt(
        state.get(
            "evidence",
            [],
        )
    )
)

    prompt = EXPOSURE_PROMPT.format(
        

    evidence_context=evidence_context,

        company_name=state.get(
            "company_name",
            "",
        ),

        ticker=state[
            "company_ticker"
        ],

        role=state.get(
            "infrastructure_role",
            "Unknown",
        ),

        industry=state.get(
            "industry",
            "",
        ),

        business_summary=state.get(
            "business_summary",
            "",
        ),
    )

    response, data, provider = (
    await research_llm
    .ainvoke_json(
        prompt,
        _extract_json,
    )
)

    data = _extract_json(
        response
    )

    exposure = _clamp(
        data.get(
            "exposure_percent",
            0,
        ),
        0,
        100,
    )

    confidence = _clamp(
        data.get(
            "confidence",
            0,
        ),
        0,
        1,
    )

    rationale = str(
        data.get(
            "rationale",
            "",
        )
    )

    reported_segment_revenue = data.get("reported_segment_revenue")
    reconciliation = {
        "status": "unavailable",
        "reported_segment_revenue": reported_segment_revenue,
        "estimated_exposure_percent": round(exposure, 2),
    }
    if reported_segment_revenue is not None:
        reconciliation["status"] = "reported_segment_revenue_available"

    evidence = list(
        state.get(
            "evidence",
            [],
        )
    )

    evidence.append(
        {
            "type":
                "ai_factory_exposure_estimate",

            "value":
                exposure,

            "confidence":
                confidence,

            "rationale":
                rationale,
        }
    )

    return {

        "ai_factory_exposure":
            round(
                exposure,
                2,
            ),

        "exposure_confidence":
            round(
                confidence,
                2,
            ),

        "exposure_rationale":
            rationale,

        "exposure_reconciliation": reconciliation,

        "evidence":
            evidence,

        "logs": [
    "[AI Factory Exposure Agent] "
    f"Estimated exposure: "
    f"{exposure:.1f}% "
    f"(confidence {confidence:.2f}) "
    f"[provider: {provider}]."
],
    }


# ============================================================
# 4. MARGIN ANALYSIS AGENT
# ============================================================

async def margin_analysis_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    operating_margin = float(
        state.get(
            "operating_margin",
            0,
        )
        or 0
    )

    margin_score = (
        calculate_margin_score(
            operating_margin
        )
    )

    return {

        "margin_score":
            margin_score,

        "logs": [
            "[Margin Analysis Agent] "
            f"Operating margin "
            f"{operating_margin:.2f}% "
            f"→ {margin_score}/5."
        ],
    }


# ============================================================
# 5. MOAT ANALYSIS AGENT
# ============================================================

async def moat_analysis_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    prompt = MOAT_PROMPT.format(

        company_name=state.get(
            "company_name",
            "",
        ),

        ticker=state[
            "company_ticker"
        ],

        role=state.get(
            "infrastructure_role",
            "Unknown",
        ),

        business_summary=state.get(
            "business_summary",
            "",
        ),

        evidence_context=format_evidence_for_prompt(
            state.get("evidence", [])
        ),
    )

    response, data, provider = (
    await qualitative_llm
    .ainvoke_json(
        prompt,
        _extract_json,
    )
)

    data = _extract_json(
         response
)
    score = int(
        round(
            _clamp(
                data.get(
                    "score",
                    0,
                ),
                0,
                5,
            )
        )
    )

    narrative = str(
        data.get(
            "narrative",
            "",
        )
    )

    return {

    "moat_score":
        score,

    "moat_narrative":
        narrative,

    "logs": [
        "[Moat Analysis Agent] "
        f"Moat score: {score}/5 "
        f"[provider: {provider}]."
    ],
}


# ============================================================
# 6. GROWTH FORECAST AGENT
# ============================================================

async def growth_forecast_agent(
    state: AIForesightState,
) -> dict[str, Any]:
    
    evidence_context = (
    format_evidence_for_prompt(
        state.get(
            "evidence",
            [],
        )
    )
)

    recent_news = (
        state.get(
            "recent_news_titles",
            [],
        )
    )

    prompt = GROWTH_PROMPT.format(

        evidence_context=evidence_context,

        company_name=state.get(
            "company_name",
            "",
        ),

        ticker=state[
            "company_ticker"
        ],

        role=state.get(
            "infrastructure_role",
            "Unknown",
        ),

        exposure=state.get(
            "ai_factory_exposure",
            0,
        ),

        revenue_growth=state.get(
            "revenue_growth",
            0,
        ),

        earnings_growth=state.get(
            "earnings_growth",
            0,
        ),

        financial_trends=state.get(
            "financial_trends",
            {},
        ),

        operating_margin=state.get(
            "operating_margin",
            0,
        ),

        recent_news="\n".join(
            recent_news
        ),

        business_summary=state.get(
            "business_summary",
            "",
        ),
    )

    response, data, provider = (
    await growth_llm
    .ainvoke_json(
        prompt,
        _extract_json,
    )
)

    data = _extract_json(
        response
    )

    forecast_cagr = _clamp(
        data.get(
            "forecast_cagr",
            0,
        ),
        0,
        150,
    )

    confidence = _clamp(
        data.get(
            "confidence",
            0,
        ),
        0,
        1,
    )

    catalysts = data.get(
        "catalysts",
        [],
    )

    if not isinstance(
        catalysts,
        list,
    ):
        catalysts = [
            str(
                catalysts
            )
        ]

    catalysts = [
        str(item)
        for item in catalysts
    ]

    scenarios = {
        "base": round(forecast_cagr, 2),
        "upside": round(min(forecast_cagr * 1.35, 150), 2),
        "downside": round(max(forecast_cagr * 0.55, 0), 2),
    }

    scenarios = build_forecast_scenarios(
        forecast_cagr,
        state.get("historical_growth", []),
        state.get("historical_operating_margin", []),
    )

    return {

        "forecast_cagr":
            round(
                forecast_cagr,
                2,
            ),

        "base_growth_cagr": scenarios["base"],
        "upside_growth_cagr": scenarios["upside"],
        "downside_growth_cagr": scenarios["downside"],
        "forecast_inputs": scenarios["inputs"],
        "forecast_formula_version": scenarios["formula_version"],

        "growth_confidence":
            round(
                confidence,
                2,
            ),

        "growth_catalysts":
            catalysts,

       "logs": [
    "[Growth Forecast Agent] "
    f"3-year AI-driven CAGR: "
    f"{forecast_cagr:.1f}% "
    f"[provider: {provider}]."
],
    }


# ============================================================
# 7. RISK ADJUSTMENT AGENT
# ============================================================

async def risk_adjustment_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    evidence_context = (
    format_evidence_for_prompt(
        state.get(
            "evidence",
            [],
        )
    )
)

    prompt = RISK_PROMPT.format(
        
    evidence_context=evidence_context,

        company_name=state.get(
            "company_name",
            "",
        ),

        ticker=state[
            "company_ticker"
        ],

        role=state.get(
            "infrastructure_role",
            "Unknown",
        ),

        exposure=state.get(
            "ai_factory_exposure",
            0,
        ),

        moat=state.get(
            "moat_score",
            0,
        ),

        operating_margin=state.get(
            "operating_margin",
            0,
        ),

        margin_score=state.get(
            "margin_score",
            0,
        ),

        forecast_cagr=state.get(
            "forecast_cagr",
            0,
        ),
    )

    response, data, provider = (
    await qualitative_llm
    .ainvoke_json(
        prompt,
        _extract_json,
    )
)


    data = _extract_json(
        response
    )

    level = str(
        data.get(
            "risk_level",
            "Moderate",
        )
    ).strip().title()

    if level not in {
        "Low",
        "Moderate",
        "High",
    }:
        level = "Moderate"

    risk_factors = data.get(
        "risk_factors",
        [],
    )

    if not isinstance(
        risk_factors,
        list,
    ):
        risk_factors = [
            str(
                risk_factors
            )
        ]

    risk_factors = [
        str(item)
        for item in risk_factors
    ]

    risk_discounts = {
        "cyclicality": 0.05 if any("cyclic" in item.lower() for item in risk_factors) else 0.0,
        "customer_concentration": 0.05 if any("customer" in item.lower() for item in risk_factors) else 0.0,
        "execution": 0.05 if any("execution" in item.lower() for item in risk_factors) else 0.0,
        "weak_evidence": round(max(0.0, 0.10 * (1 - float(state.get("exposure_confidence", 0)))), 2),
    }
    adjustment = calculate_risk_adjustment(risk_discounts)

    return {

        "risk_level":
            level,

        "risk_adjustment":
            round(
                adjustment,
                2,
            ),

        "risk_factors":
            risk_factors,

        "risk_discounts": risk_discounts,

        "logs": [
    "[Risk Adjustment Agent] "
    f"Risk: {level}; "
    f"multiplier: {adjustment:.2f} "
    f"[provider: {provider}]."
],
    }


# ============================================================
# 8. DETERMINISTIC RANKING AGENT
# ============================================================

async def ranking_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    moat_score = float(
        state.get(
            "moat_score",
            0,
        )
    )

    margin_score = int(
        state.get(
            "margin_score",
            1,
        )
    )

    forecast_cagr = float(
        state.get(
            "forecast_cagr",
            0,
        )
    )

    risk_adjustment = float(
        state.get(
            "risk_adjustment",
            1,
        )
    )

    tafgs_score = (
        calculate_tafgs(
            moat_score,
            margin_score,
            forecast_cagr,
        )
    )

    adjusted_score = (
        apply_risk_adjustment(
            tafgs_score,
            risk_adjustment,
        )
    )

    return {

        "tafgs_score":
            tafgs_score,

        "risk_adjusted_tafgs_score":
            adjusted_score,

        "logs": [
            "[Ranking Agent] "
            f"TAFGS = {tafgs_score:.2f}; "
            f"risk-adjusted = "
            f"{adjusted_score:.2f}."
        ],
    }


# ============================================================
# 9. FINAL VALIDATION
# ============================================================

async def validation_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    errors: list[str] = []

    moat = float(
        state.get(
            "moat_score",
            0,
        )
    )

    margin_score = int(
        state.get(
            "margin_score",
            0,
        )
    )

    exposure = float(
        state.get(
            "ai_factory_exposure",
            0,
        )
    )

    forecast = float(
        state.get(
            "forecast_cagr",
            0,
        )
    )

    risk_adjustment = float(
        state.get(
            "risk_adjustment",
            0,
        )
    )

    if not 0 <= moat <= 5:
        errors.append(
            "Moat score outside 0-5."
        )

    if not 1 <= margin_score <= 5:
        errors.append(
            "Margin score outside 1-5."
        )

    if not 0 <= exposure <= 100:
        errors.append(
            "Exposure outside 0-100."
        )

    if forecast < 0:
        errors.append(
            "Forecast CAGR is negative."
        )

    if not 0.50 <= risk_adjustment <= 1.00:
        errors.append(
            "Risk multiplier outside 0.50-1.00."
        )

    expected_tafgs = (
        calculate_tafgs(
            moat,
            margin_score,
            forecast,
        )
    )

    actual_tafgs = float(
        state.get(
            "tafgs_score",
            0,
        )
    )

    if (
        abs(
            expected_tafgs
            - actual_tafgs
        )
        > 0.01
    ):
        errors.append(
            "TAFGS calculation mismatch."
        )

    expected_adjusted = (
        apply_risk_adjustment(
            expected_tafgs,
            risk_adjustment,
        )
    )

    actual_adjusted = float(
        state.get(
            "risk_adjusted_tafgs_score",
            0,
        )
    )

    if (
        abs(
            expected_adjusted
            - actual_adjusted
        )
        > 0.01
    ):
        errors.append(
            "Risk-adjusted score mismatch."
        )

    if errors:

        feedback = "; ".join(
            errors
        )

        return {
            "validation_status":
                "FAIL",

            "validation_feedback":
                feedback,

            "logs": [
                "[Validator] "
                f"Deterministic validation failed: "
                f"{feedback}"
            ],
        }

    if not ENABLE_LLM_VALIDATOR:

        return {

        "validation_status":
            "PASS",

        "validation_feedback":
            "Deterministic validation passed.",

        "logs": [
            "[Validator] "
            "Deterministic validation passed. "
            "LLM cross-check disabled to conserve quota."
        ],
        }

    # --------------------------------------------------------
    # LLM CROSS-CHECK
    # --------------------------------------------------------

    prompt = VALIDATION_PROMPT.format(

        ticker=state[
            "company_ticker"
        ],

        role=state.get(
            "infrastructure_role",
            "Unknown",
        ),

        exposure=exposure,

        moat=moat,

        margin=state.get(
            "operating_margin",
            0,
        ),

        margin_score=margin_score,

        forecast_cagr=forecast,

        risk_level=state.get(
            "risk_level",
            "Unknown",
        ),

        risk_adjustment=risk_adjustment,

        tafgs=expected_tafgs,

        adjusted=expected_adjusted,
    )

    try:

        response = (
            await validator_llm
            .ainvoke(
                prompt
            )
        )

        response_text = (
            _response_text(
                response
            )
            .strip()
        )

        if (
            response_text
            .upper()
            .startswith(
                "FAIL"
            )
        ):

            return {

                "validation_status":
                    "FAIL",

                "validation_feedback":
                    response_text,

                "logs": [
                    "[Validator / OpenAI] "
                    f"{response_text}"
                ],
            }

    except Exception as exc:

        # Deterministic validation already passed.
        return {

            "validation_status":
                "PASS",

            "validation_feedback":
                (
                    "Deterministic validation passed; "
                    f"LLM cross-check unavailable: {exc}"
                ),

            "logs": [
                "[Validator] "
                "Deterministic validation passed."
            ],
        }

    return {

        "validation_status":
            "PASS",

        "validation_feedback":
            "PASS",

        "logs": [
            "[Validator / OpenAI] "
            "Cross-validation passed."
        ],
    }


# ============================================================
# 10. REPORT AGENT
# ============================================================

async def report_agent(
    state: AIForesightState,
) -> dict[str, Any]:

    prompt = REPORT_PROMPT.format(

        company_name=state.get(
            "company_name",
            "",
        ),

        ticker=state[
            "company_ticker"
        ],

        role=state.get(
            "infrastructure_role",
            "Unknown",
        ),

        exposure=state.get(
            "ai_factory_exposure",
            0,
        ),

        exposure_rationale=state.get(
            "exposure_rationale",
            "",
        ),

        moat=state.get(
            "moat_score",
            0,
        ),

        moat_narrative=state.get(
            "moat_narrative",
            "",
        ),

        operating_margin=state.get(
            "operating_margin",
            0,
        ),

        margin_score=state.get(
            "margin_score",
            0,
        ),

        forecast_cagr=state.get(
            "forecast_cagr",
            0,
        ),

        growth_catalysts=", ".join(
            state.get(
                "growth_catalysts",
                [],
            )
        ),

        risk_level=state.get(
            "risk_level",
            "Unknown",
        ),

        risk_factors=", ".join(
            state.get(
                "risk_factors",
                [],
            )
        ),

        tafgs=state.get(
            "tafgs_score",
            0,
        ),

        adjusted=state.get(
            "risk_adjusted_tafgs_score",
            0,
        ),
    )

    try:

        response = (
    await report_llm
    .ainvoke(
        prompt
    )
)

        report = _response_text(
            response
        ).strip()

    except Exception:

        report = (
            f"{state.get('company_name', '')} "
            f"has an AI Factory role of "
            f"{state.get('infrastructure_role', 'Unknown')}."
        )

    return {

        "report":
            report,

        "report_json": {
            "ticker": state["company_ticker"],
            "role": state.get("infrastructure_role", "Unknown"),
            "scores": {
                "tafgs": state.get("tafgs_score", 0),
                "risk_adjusted_tafgs": state.get("risk_adjusted_tafgs_score", 0),
            },
            "scenarios": {
                "base": state.get("base_growth_cagr", state.get("forecast_cagr", 0)),
                "upside": state.get("upside_growth_cagr", 0),
                "downside": state.get("downside_growth_cagr", 0),
            },
            "evidence": state.get("evidence", []),
        },

        "logs": [
            "[Report Agent] "
            "Research summary generated."
        ],
    }
    adjustment = calculate_risk_adjustment(risk_discounts)