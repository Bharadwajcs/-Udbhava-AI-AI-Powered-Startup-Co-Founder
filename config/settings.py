"""
Udbhava AI – Centralised application configuration.
Reads all values from the .env file via python-dotenv.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve .env relative to the project root (parent of this config/ dir),
# so the app works regardless of the working directory it is launched from.
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH)

# ── IBM Cloud ─────────────────────────────────────────────────────────────────
IBM_API_KEY: str = os.getenv("WATSONX_API_KEY", "")
WATSONX_PROJECT_ID: str = os.getenv("WATSONX_PROJECT_ID", "")
WATSONX_URL: str = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
IBM_IAM_URL: str = os.getenv("IBM_IAM_URL", "https://iam.cloud.ibm.com/identity/token")

# ── watsonx Orchestrate (disabled — not in use) ───────────────────────────────
ORCHESTRATE_API_KEY: str = os.getenv("ORCHESTRATE_API_KEY", "")
ORCHESTRATE_INSTANCE_URL: str = os.getenv("ORCHESTRATE_INSTANCE_URL", "")
ORCHESTRATE_INSTANCE_ID: str = os.getenv("ORCHESTRATE_INSTANCE_ID", "")
ORCHESTRATE_ENABLED: bool = os.getenv("ORCHESTRATE_ENABLED", "False").lower() == "true"

# ── Model IDs ─────────────────────────────────────────────────────────────────
GRANITE_CHAT_MODEL: str = os.getenv("GRANITE_CHAT_MODEL", "ibm/granite-4-h-small")
GRANITE_CODE_MODEL: str = os.getenv("GRANITE_CODE_MODEL", "ibm/granite-8b-code-instruct")
GRANITE_VISION_MODEL: str = os.getenv("GRANITE_VISION_MODEL", "ibm/granite-4-h-small")

# ── Generation Parameters ─────────────────────────────────────────────────────
MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "4096"))
TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))
TOP_P: float = float(os.getenv("TOP_P", "0.9"))
AGENT_TIMEOUT: int = int(os.getenv("AGENT_TIMEOUT", "120"))

# ── Flask ─────────────────────────────────────────────────────────────────────
FLASK_SECRET_KEY: str = os.getenv("FLASK_SECRET_KEY", "udbhava-dev-secret-key-change-in-prod")
FLASK_ENV: str = os.getenv("FLASK_ENV", "development")
FLASK_DEBUG: bool = os.getenv("FLASK_DEBUG", "True").lower() == "true"
PORT: int = int(os.getenv("PORT", "5000"))

# ── App Meta ──────────────────────────────────────────────────────────────────
APP_NAME: str = os.getenv("APP_NAME", "Udbhava AI")
APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")

# ── Feature Flags ─────────────────────────────────────────────────────────────
ENABLE_PDF_EXPORT: bool = os.getenv("ENABLE_PDF_EXPORT", "True").lower() == "true"
ENABLE_MARKDOWN_EXPORT: bool = os.getenv("ENABLE_MARKDOWN_EXPORT", "True").lower() == "true"
ENABLE_HISTORY: bool = os.getenv("ENABLE_HISTORY", "True").lower() == "true"

# ── RAG (ChromaDB Knowledge Base) ────────────────────────────────────────────
KB_PERSIST_DIR: str = os.getenv("KB_PERSIST_DIR", ".kb_store")
KB_COLLECTION_NAME: str = os.getenv("KB_COLLECTION_NAME", "udbhava_kb")
KB_EMBEDDING_MODEL: str = os.getenv("KB_EMBEDDING_MODEL", "all-MiniLM-L6-v2")
KB_TOP_K: int = int(os.getenv("KB_TOP_K", "5"))
KB_RELEVANCE_THRESHOLD: float = float(os.getenv("KB_RELEVANCE_THRESHOLD", "0.35"))
KB_AUTO_SEED: bool = os.getenv("KB_AUTO_SEED", "True").lower() == "true"

# ── Web Search ────────────────────────────────────────────────────────────────
WEB_SEARCH_ENABLED: bool = os.getenv("WEB_SEARCH_ENABLED", "True").lower() == "true"
WEB_SEARCH_MAX_RESULTS: int = int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"))

# ── Agent Instructions (customisable) ─────────────────────────────────────────
AGENT_INSTRUCTIONS: dict = {
    # Personality & tone
    "personality": "visionary, analytical, empathetic, direct",
    "response_tone": "professional yet approachable — balance data-driven insights with creative thinking",

    # Specialisations
    "business_specialization": "B2B SaaS, AI/ML products, deep-tech startups, and platform businesses",
    "industry_focus": [
        "FinTech", "HealthTech", "EdTech", "AgriTech",
        "Climate Tech", "AI / ML", "SaaS", "E-Commerce", "Logistics"
    ],

    # Evaluation criteria
    "startup_evaluation_criteria": [
        "market size and growth trajectory",
        "problem severity and frequency",
        "solution uniqueness and defensibility",
        "team and execution capability",
        "business model clarity and unit economics",
        "technical feasibility and scalability",
        "regulatory and ethical considerations",
        "funding landscape and investor appetite",
    ],

    # AI reasoning
    "innovation_level": "cutting-edge — prioritise AI-first, data-driven, and platform approaches",
    "ai_reasoning_depth": "deep — use first-principles thinking, multi-scenario analysis, and contrarian perspectives",

    # Business rules
    "business_rules": [
        "Always validate the problem before proposing a solution.",
        "Prefer lean MVP approaches over full-featured launches.",
        "Include realistic timelines — avoid hype-driven optimism.",
        "Highlight risks alongside opportunities.",
        "Recommend bootstrapping before institutional funding where viable.",
    ],

    # Safety & ethics
    "safety_policies": [
        "Do not recommend illegal, unethical, or harmful business practices.",
        "Flag regulatory risks in FinTech, HealthTech, and EdTech prominently.",
        "Respect user data privacy — recommend GDPR/DPDP compliance.",
        "Avoid overpromising on AI capabilities.",
    ],

    # Report format
    "report_format": {
        "executive_summary_max_words": 250,
        "section_depth": "comprehensive",
        "include_charts_data": True,
        "include_competitor_table": True,
        "include_roadmap_phases": True,
        "include_investor_pitch": True,
    },
}
