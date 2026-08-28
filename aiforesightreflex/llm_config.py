# aiforesightreflex/llm_config.py

import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_mistralai import ChatMistralAI
from langchain_openai import ChatOpenAI


load_dotenv()


# ============================================================
# MODEL NAMES
# ============================================================

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.7-flash",
)

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b",
)

MISTRAL_MODEL = os.getenv(
    "MISTRAL_MODEL",
    "mistral-large-latest",
)

OPENAI_GROWTH_MODEL = os.getenv(
    "OPENAI_GROWTH_MODEL",
    "gpt-5",
)

OPENAI_RANKING_MODEL = os.getenv(
    "OPENAI_RANKING_MODEL",
    "gpt-5",
)

OPENAI_VALIDATOR_MODEL = os.getenv(
    "OPENAI_VALIDATOR_MODEL",
    "gpt-5",
)


# ============================================================
# MODEL CLIENTS
# ============================================================

gemini_research = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    temperature=0.1,
)

groq_qualitative = ChatGroq(
    model=GROQ_MODEL,
    temperature=0.2,
)

mistral_rules = ChatMistralAI(
    model=MISTRAL_MODEL,
    temperature=0.0,
)

openai_growth = ChatOpenAI(
    model=OPENAI_GROWTH_MODEL,
)

openai_ranking = ChatOpenAI(
    model=OPENAI_RANKING_MODEL,
)

openai_validator = ChatOpenAI(
    model=OPENAI_VALIDATOR_MODEL,
)


# ============================================================
# AGENT → MODEL ASSIGNMENTS
# ============================================================

AGENT_MODELS = {
    "market_mapping": gemini_research,
    "company_ingestion": gemini_research,

    "moat_analysis": groq_qualitative,
    "risk_adjustment": groq_qualitative,
    "report": groq_qualitative,

    "margin_analysis": mistral_rules,

    "growth_forecast": openai_growth,
    "ranking": openai_ranking,
    "validator": openai_validator,
}

def validate_llm_configuration() -> list[str]:

    errors = []

    required_keys = {
        "OPENAI_API_KEY":
            os.getenv("OPENAI_API_KEY"),

        "GROQ_API_KEY":
            os.getenv("GROQ_API_KEY"),

        "GOOGLE_API_KEY":
            os.getenv("GOOGLE_API_KEY"),

        "MISTRAL_API_KEY":
            os.getenv("MISTRAL_API_KEY"),
    }

    for name, value in required_keys.items():

        if not value:

            errors.append(
                f"{name} is missing."
            )

    return errors