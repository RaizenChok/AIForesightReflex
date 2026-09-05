# AIForesight: AI Factory Intelligence Platform

A Deep Research Multi-Agent System designed to systematically identify, score, and rank public companies positioned to achieve superior equity growth over the next 3 years, driven by the global build-out of AI Factories and hyperscale data centers.

## System Architecture

AIForesight utilizes a modular LangGraph network, leveraging Model Diversity to distribute cognitive load across specialized LLMs, avoiding confirmation bias. 

*   **Data Ingestion (Gemini 1.5 Pro):** Market Mapping & Company Ingestion.
*   **Qualitative Reasoning (Claude 3.5 Sonnet):** Moat Analysis & Risk Adjustment.
*   **Logic & Arithmetic (OpenAI GPT-4o & o1):** Margin Analysis, Growth Forecasting, Ranking, and the Validator node.
*   **Synthesis (Llama-3 via Groq):** Report generation.

The final Top 20 ranking is calculated using the Total AI Factory Growth Score (TAFGS):
$TAFGS = (\text{Moat Score} \times \text{Operating Margin Score}) \times \text{Forecast AI-Driven Growth}$

## Prerequisites & Tech Stack

*   **Package Manager:** `uv`
*   **Web Framework:** Reflex (Pure Python to React compilation)
*   **Database:** Supabase (PostgreSQL) + SQLModel
*   **AI Orchestration:** LangGraph & LangChain

## Installation & Setup

### Configuration

AI Factory capex weights can be overridden with `AI_FACTORY_WEIGHT_*` variables
from `.env`. The five configured values are normalized to a 100% total at
runtime. Research results retain run IDs, source claims, historical financial
series, scenario CAGR values, risk discounts, and Markdown/JSON report output.
Companies enter the ranking only after successful validation and an eligible
public-listing review. See `.env.example` for all supported settings.

**1. Clone and Prepare the Environment**
Ensure you have `uv` installed, then set up the project to bypass default library builds.
```bash
uv init
uv add reflex
uv run reflex init
# Add the following to pyproject.toml to prevent build conflicts:
# [tool.uv]
# package = false
```
**2. Install Dependencies**
```bash
uv add "reflex[db]" sqlmodel psycopg2-binary langchain-openai langchain-anthropic langchain-google-genai langchain-groq langgraph
```
**3. Configure Environment Variables
**Database**
DATABASE_URL="postgresql://postgres.[project-ref]:[password]@[aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres](https://aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres)"

**AI Providers**
```bash
# ==========================================
# API KEYS
# ==========================================

OPENAI_API_KEY=
GROQ_API_KEY=
GOOGLE_API_KEY=
TAVILY_API_KEY=
OPENROUTER_API_KEY=

# Optional
MISTRAL_API_KEY=""

# GitHub is NOT an LLM provider anymore.
# Keep only if we later use GitHub API / Actions.
GITHUB_TOKEN=

# ============================================================
# OLLAMA
# ============================================================

USE_OLLAMA=true

OLLAMA_BASE_URL=http://localhost:11434/v1

# ============================================================
# OPENROUTER
# ============================================================

USE_OPENROUTER=true

OPENROUTER_BASE_URL=https://openrouter.ai/api/v1


# ============================================================
# DIRECT PROVIDER CONDITION
# ============================================================

USE_DIRECT_PROVIDERS=true

# ============================================================
# TOKEN SAVING
# ============================================================

# Keep validation deterministic unless explicitly enabled.
ENABLE_LLM_VALIDATOR=false

# ============================================================
# TAVILY
# ============================================================

TAVILY_SEARCH_DEPTH=basic
TAVILY_MAX_RESULTS=5
TAVILY_CACHE_MINUTES=360

# ==========================================
# MODEL CONFIGURATION
# ==========================================

# Google Gemini
GEMINI_MODEL=gemini-3.7-flash

# Groq
GROQ_MODEL=openai/gpt-oss-120b

# Mistral
MISTRAL_MODEL=mistral-large-latest

# OpenAI
OPENAI_MODEL=gpt-5

# Ollama
OLLAMA_MODEL=gemma3:4b
USE_OLLAMA=false

# OpenRouter
OPENROUTER_RESEARCH_MODEL=openrouter/free
OPENROUTER_QUALITATIVE_MODEL=openrouter/free
OPENROUTER_GROWTH_MODEL=openrouter/free
OPENROUTER_VALIDATOR_MODEL=openrouter/free
    

# ==========================================
# SEC CONFIGURATION
# ==========================================

SEC_USER_AGENT=AIForesight academic-research your.email@example.com
SEC_MAX_FILINGS=2
```
**4. Initialize and Migrate the Database**
```bash
uv run reflex db init
uv run reflex db makemigrations --message "Initialize AIForesight tables"
uv run reflex db migrate
```
**5. Run Application**
```bash
uv run reflex run
```

