# aiforesightreflex/llm_config.py

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

from langchain_google_genai import (
    ChatGoogleGenerativeAI,
)

from langchain_groq import (
    ChatGroq,
)

from langchain_openai import (
    ChatOpenAI,
)


# ============================================================
# LOAD ENVIRONMENT
# ============================================================

load_dotenv()


# ============================================================
# HELPERS
# ============================================================

def _env_bool(
    name: str,
    default: bool = False,
) -> bool:
    """
    Read boolean environment variables safely.
    """

    raw = os.getenv(name)

    if raw is None:
        return default

    return (
        raw.strip().lower()
        in {
            "1",
            "true",
            "yes",
            "on",
        }
    )


# ============================================================
# FEATURE FLAGS
# ============================================================

USE_OLLAMA = _env_bool(
    "USE_OLLAMA",
    False,
)

USE_OPENROUTER = _env_bool(
    "USE_OPENROUTER",
    True,
)

USE_DIRECT_PROVIDERS = _env_bool(
    "USE_DIRECT_PROVIDERS",
    True,
)

ENABLE_LLM_VALIDATOR = _env_bool(
    "ENABLE_LLM_VALIDATOR",
    False,
)


# ============================================================
# ENVIRONMENT MODEL NAMES
# ============================================================

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "gemma3:4b",
)

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434/v1",
)


OPENROUTER_BASE_URL = os.getenv(
    "OPENROUTER_BASE_URL",
    "https://openrouter.ai/api/v1",
)

OPENROUTER_RESEARCH_MODEL = os.getenv(
    "OPENROUTER_RESEARCH_MODEL",
    "openrouter/free",
)

OPENROUTER_QUALITATIVE_MODEL = os.getenv(
    "OPENROUTER_QUALITATIVE_MODEL",
    "openrouter/free",
)

OPENROUTER_GROWTH_MODEL = os.getenv(
    "OPENROUTER_GROWTH_MODEL",
    "openrouter/free",
)

OPENROUTER_VALIDATOR_MODEL = os.getenv(
    "OPENROUTER_VALIDATOR_MODEL",
    "openrouter/free",
)


GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.7-flash",
)

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b",
)

OPENAI_MODEL = os.getenv(
    "OPENAI_MODEL",
    "gpt-5",
)


# ============================================================
# FALLBACK ROUTER
# ============================================================

class FallbackChatModel:
    """
    Logical AIForesight LLM.

    Each instance contains multiple possible provider backends.

    Example:

        Ollama
          ↓ failure
        OpenRouter
          ↓ failure
        Gemini

    Provider quota/runtime errors no longer immediately kill
    the research graph.
    """

    def __init__(
        self,
        name: str,
        backends: list[
            tuple[str, Any | None]
        ],
    ) -> None:

        self.name = name

        self.backends = [
            (provider_name, model)
            for (
                provider_name,
                model,
            )
            in backends
            if model is not None
        ]

    @property
    def provider_names(
        self,
    ) -> list[str]:

        return [
            provider_name
            for (
                provider_name,
                _
            )
            in self.backends
        ]

    async def ainvoke(
        self,
        prompt: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Invoke each provider until one succeeds.
        """

        if not self.backends:

            raise RuntimeError(
                f"No providers configured "
                f"for route '{self.name}'."
            )

        failures: list[str] = []

        for (
            provider_name,
            model,
        ) in self.backends:

            try:

                response = (
                    await model.ainvoke(
                        prompt,
                        **kwargs,
                    )
                )

                # --------------------------------------------
                # Attach AIForesight provider metadata
                # when the returned response supports it.
                # --------------------------------------------

                try:

                    metadata = getattr(
                        response,
                        "response_metadata",
                        None,
                    )

                    if isinstance(
                        metadata,
                        dict,
                    ):

                        metadata[
                            "aiforesight_provider"
                        ] = provider_name

                        metadata[
                            "aiforesight_route"
                        ] = self.name

                except Exception:
                    pass

                return response

            except Exception as exc:

                failures.append(
                    f"{provider_name}: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                )

                continue

        raise RuntimeError(
            f"All providers failed for "
            f"route '{self.name}'. "
            + " | ".join(
                failures
            )
        )

    async def ainvoke_json(
        self,
        prompt: Any,
        parser,
        **kwargs: Any,
    ) -> tuple[Any, dict[str, Any], str]:
        return await ainvoke_json(
            self,
            prompt,
            parser,
            **kwargs,
        )

async def ainvoke_json(
    self,
    prompt: Any,
    parser,
    **kwargs: Any,
) -> tuple[Any, dict[str, Any], str]:
    """
    Invoke providers until BOTH conditions succeed:

    1. The model request succeeds.
    2. The returned response parses as valid structured JSON.

    This is important for local/free models that may return
    commentary, safety text, markdown, or malformed JSON.

    Returns:
        response
        parsed_data
        provider_name
    """

    if not self.backends:

        raise RuntimeError(
            f"No providers configured "
            f"for route '{self.name}'."
        )

    failures: list[str] = []

    for (
        provider_name,
        model,
    ) in self.backends:

        try:

            # -----------------------------------------------
            # CALL PROVIDER
            # -----------------------------------------------

            response = (
                await model.ainvoke(
                    prompt,
                    **kwargs,
                )
            )

            # -----------------------------------------------
            # VALIDATE RESPONSE STRUCTURE
            #
            # This is the important change.
            #
            # A successful HTTP/model request does NOT count
            # as successful unless our parser accepts it.
            # -----------------------------------------------

            parsed_data = parser(
                response
            )

            # -----------------------------------------------
            # ATTACH DIAGNOSTIC METADATA
            # -----------------------------------------------

            try:

                metadata = getattr(
                    response,
                    "response_metadata",
                    None,
                )

                if isinstance(
                    metadata,
                    dict,
                ):

                    metadata[
                        "aiforesight_provider"
                    ] = provider_name

                    metadata[
                        "aiforesight_route"
                    ] = self.name

            except Exception:
                pass

            # -----------------------------------------------
            # SUCCESS
            # -----------------------------------------------

            return (
                response,
                parsed_data,
                provider_name,
            )

        except Exception as exc:

            # -----------------------------------------------
            # PROVIDER OR PARSER FAILED
            #
            # Continue to the NEXT provider.
            # -----------------------------------------------

            failures.append(
                f"{provider_name}: "
                f"{type(exc).__name__}: "
                f"{exc}"
            )

            continue

    # =======================================================
    # EVERY PROVIDER FAILED
    # =======================================================

    raise RuntimeError(
        f"All providers failed or returned invalid "
        f"structured output for route '{self.name}'. "
        + " | ".join(
            failures
        )
    )

# ============================================================
# PROVIDER BUILDERS
# ============================================================

def _build_ollama() -> Any | None:
    """
    Ollama local inference.

    Disabled safely while Ollama is not installed.
    """

    if not USE_OLLAMA:
        return None

    return ChatOpenAI(
        model=OLLAMA_MODEL,

        base_url=OLLAMA_BASE_URL,

        # Ollama's local OpenAI-compatible endpoint
        # does not require a real OpenAI API key.
        api_key="ollama",

        temperature=0.1,

        timeout=180,

        max_retries=0,
    )


def _build_openrouter(
    model_name: str,
) -> Any | None:
    """
    OpenRouter through its OpenAI-compatible endpoint.
    """

    if not USE_OPENROUTER:
        return None

    api_key = os.getenv(
        "OPENROUTER_API_KEY",
        "",
    ).strip()

    if not api_key:
        return None

    return ChatOpenAI(
        model=model_name,

        base_url=OPENROUTER_BASE_URL,

        api_key=api_key,

        temperature=0.1,

        timeout=120,

        max_retries=1,

        default_headers={
            "HTTP-Referer":
                "http://localhost:3000",

            "X-Title":
                "AIForesight",
        },
    )


def _build_gemini() -> Any | None:

    if not USE_DIRECT_PROVIDERS:
        return None

    api_key = os.getenv(
        "GOOGLE_API_KEY",
        "",
    ).strip()

    if not api_key:
        return None

    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,

        google_api_key=api_key,

        temperature=0.1,

        max_retries=0,
    )


def _build_groq() -> Any | None:

    if not USE_DIRECT_PROVIDERS:
        return None

    api_key = os.getenv(
        "GROQ_API_KEY",
        "",
    ).strip()

    if not api_key:
        return None

    return ChatGroq(
        model=GROQ_MODEL,

        groq_api_key=api_key,

        temperature=0.1,

        max_retries=0,
    )


def _build_openai() -> Any | None:

    if not USE_DIRECT_PROVIDERS:
        return None

    api_key = os.getenv(
        "OPENAI_API_KEY",
        "",
    ).strip()

    if not api_key:
        return None

    return ChatOpenAI(
        model=OPENAI_MODEL,

        api_key=api_key,

        temperature=0.1,

        timeout=120,

        max_retries=1,
    )


# ============================================================
# BUILD SHARED PROVIDERS
# ============================================================

ollama = (
    _build_ollama()
)

gemini = (
    _build_gemini()
)

gemini_research = gemini

groq = (
    _build_groq()
)

groq_qualitative = groq

openai = (
    _build_openai()
)

openai_growth = openai
openai_ranking = openai
openai_validator = openai
mistral_rules = None


openrouter_research = (
    _build_openrouter(
        OPENROUTER_RESEARCH_MODEL
    )
)

openrouter_qualitative = (
    _build_openrouter(
        OPENROUTER_QUALITATIVE_MODEL
    )
)

openrouter_growth = (
    _build_openrouter(
        OPENROUTER_GROWTH_MODEL
    )
)

openrouter_validator = (
    _build_openrouter(
        OPENROUTER_VALIDATOR_MODEL
    )
)


# ============================================================
# LOGICAL AIFORESIGHT ROUTES
# ============================================================

# ------------------------------------------------------------
# Research / ingestion / exposure
# ------------------------------------------------------------

research_llm = FallbackChatModel(
    name="research",

    backends=[
        (
            "Ollama",
            ollama,
        ),

        (
            "OpenRouter",
            openrouter_research,
        ),

        (
            "Gemini",
            gemini,
        ),
    ],
)


# ------------------------------------------------------------
# Moat / Risk
# ------------------------------------------------------------

qualitative_llm = FallbackChatModel(
    name="qualitative",

    backends=[
        (
            "Ollama",
            ollama,
        ),

        (
            "OpenRouter",
            openrouter_qualitative,
        ),

        (
            "Groq",
            groq,
        ),
    ],
)


# ------------------------------------------------------------
# Growth forecast
#
# This is one of the most financially important inference
# operations, so cloud models remain preferred.
# ------------------------------------------------------------

growth_llm = FallbackChatModel(
    name="growth",

    backends=[
        (
            "OpenRouter",
            openrouter_growth,
        ),

        (
            "OpenAI",
            openai,
        ),

        (
            "Ollama",
            ollama,
        ),
    ],
)


# ------------------------------------------------------------
# Validator
# ------------------------------------------------------------

validator_llm = FallbackChatModel(
    name="validator",

    backends=[
        (
            "OpenRouter",
            openrouter_validator,
        ),

        (
            "OpenAI",
            openai,
        ),

        (
            "Ollama",
            ollama,
        ),
    ],
)


# ------------------------------------------------------------
# Report generation
# ------------------------------------------------------------

report_llm = FallbackChatModel(
    name="report",

    backends=[
        (
            "Ollama",
            ollama,
        ),

        (
            "OpenRouter",
            openrouter_qualitative,
        ),

        (
            "Groq",
            groq,
        ),
    ],
)


# ============================================================
# DIAGNOSTICS
# ============================================================

def configured_routes() -> dict[
    str,
    list[str],
]:
    """
    Return active providers without exposing credentials.
    """

    return {

        "research":
            research_llm
            .provider_names,

        "qualitative":
            qualitative_llm
            .provider_names,

        "growth":
            growth_llm
            .provider_names,

        "validator":
            validator_llm
            .provider_names,

        "report":
            report_llm
            .provider_names,
    }