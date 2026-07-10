"""
ceo_agent.py
────────────
CEO Agent — the orchestrating intelligence of Udbhava AI.

RAG-enhanced:
  • Coordinates all specialist agents (market, tech, business).
  • Each specialist agent now retrieves evidence before generating.
  • CEO synthesises all outputs + aggregates all source citations.
  • Final blueprint includes a `references` section for full traceability.
"""

import logging
import re
from typing import Any, Optional

from .base_agent import BaseAgent
from .market_agent import MarketResearchAgent
from .tech_agent import TechnicalArchitectAgent
from .business_agent import BusinessStrategyAgent
from utils.orchestrate_client import orchestrate
from utils.retriever import retrieve, build_rag_preamble
from utils.knowledge_base import seed_knowledge_base, count as kb_count
from config.settings import KB_AUTO_SEED

logger = logging.getLogger(__name__)


class CEOAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "CEO Agent"

    @property
    def role(self) -> str:
        return (
            "the Chief Executive AI Co-Founder — a visionary startup leader who thinks "
            "like a YC partner, speaks like a seasoned entrepreneur, and codes like a CTO. "
            "You coordinate all specialist agents, synthesise their evidence-backed insights, "
            "and produce a cohesive, investment-ready startup blueprint with full source citations."
        )

    # ── Specialist agents ─────────────────────────────────────────────────────

    def __init__(self) -> None:
        self.market_agent   = MarketResearchAgent()
        self.tech_agent     = TechnicalArchitectAgent()
        self.business_agent = BusinessStrategyAgent()
        self._ensure_kb_seeded()

    def _ensure_kb_seeded(self) -> None:
        """Auto-seed the knowledge base on first startup."""
        if KB_AUTO_SEED:
            try:
                added = seed_knowledge_base()
                if added:
                    logger.info("[CEO] Knowledge base seeded with %d documents.", added)
            except Exception as exc:
                logger.warning("[CEO] KB seeding failed (non-fatal): %s", exc)

    # ── Main run ──────────────────────────────────────────────────────────────

    def run(self, idea: str, context: Optional[dict] = None) -> dict[str, Any]:
        """
        RAG-enhanced orchestration pipeline:
          1. Try IBM watsonx Orchestrate (if enabled).
          2. Fallback: run all specialist agents sequentially.
          3. CEO synthesises + compiles full source references.
        """
        logger.info("[CEO] ─── Blueprint generation started ─── idea: %s…", idea[:80])

        # Step 1 — Try Orchestrate workflow
        orchestrate_result = orchestrate.invoke_startup_workflow(idea, context or {})
        if orchestrate_result and orchestrate_result.get("status") == "completed":
            logger.info("[CEO] Using IBM watsonx Orchestrate result")
            return self._synthesise(idea, orchestrate_result.get("output", {}))

        # Step 2 — Direct sequential agent execution
        logger.info("[CEO] Sequential agent execution (Orchestrate fallback)")

        logger.info("[CEO] → Market Research Agent (RAG + web)…")
        market_data = self.market_agent.run(idea)

        logger.info("[CEO] → Technical Architect Agent (RAG + web)…")
        tech_data = self.tech_agent.run(idea, context={"market": market_data})

        logger.info("[CEO] → Business Strategy Agent (RAG + web)…")
        business_data = self.business_agent.run(
            idea, context={"market": market_data, "tech": tech_data}
        )

        logger.info("[CEO] → CEO Synthesis…")
        raw_context = {
            "market":   market_data,
            "tech":     tech_data,
            "business": business_data,
        }
        return self._synthesise(idea, raw_context)

    # ── Synthesis ─────────────────────────────────────────────────────────────

    def _synthesise(self, idea: str, context: dict) -> dict[str, Any]:
        """
        CEO retrieves top-level context, then synthesises all agent outputs
        into the final structured blueprint with references.
        """
        market   = context.get("market", {})
        tech     = context.get("tech", {})
        business = context.get("business", {})

        # Pre-compute nested .get() calls to avoid {{}} issues inside f-strings
        market_tam        = market.get("market_opportunity", {}).get("tam", "N/A")
        top_competitors   = [c.get("name") for c in market.get("competitor_analysis", [])[:3]]
        top_trends        = market.get("industry_trends", [])[:3]
        tech_stack_keys   = list(tech.get("tech_stack", {}).keys())
        mvp_features      = tech.get("mvp_features", [])[:4]
        arch_pattern      = tech.get("system_architecture", {}).get("pattern", "N/A")
        revenue_primary   = business.get("revenue_model", {}).get("primary", "N/A")
        funding_rec       = business.get("funding", {}).get("recommendation", "N/A")
        funding_raise     = business.get("funding", {}).get("target_raise", "N/A")
        pitch_snippet     = str(business.get("investor_pitch", ""))[:300]

        # CEO's own RAG retrieval for executive synthesis
        evidence = retrieve(
            query_text=f"startup executive summary vision {idea[:100]}",
            web_queries=[
                f"successful startup {idea[:80]} case study",
                f"startup idea validation {idea[:60]}",
            ],
            force_web=True,
        )
        preamble = build_rag_preamble(evidence, self.name)

        prompt = preamble + f"""
You are the CEO synthesising a startup blueprint for this idea:

STARTUP IDEA: {idea}

MARKET RESEARCH SUMMARY:
- Target Audience: {market.get('target_audience', 'N/A')}
- USP: {market.get('usp', 'N/A')}
- Market TAM: {market_tam}
- Top Competitors: {top_competitors}
- Trends: {top_trends}

TECHNICAL SUMMARY:
- Stack: {tech_stack_keys}
- MVP Features: {mvp_features}
- Architecture: {arch_pattern}

BUSINESS SUMMARY:
- Revenue Model: {revenue_primary}
- Funding: {funding_rec} — {funding_raise}
- Pitch: {pitch_snippet}

Synthesise all of the above + the retrieved evidence into a cohesive executive blueprint.
Label insights as [KB], [WEB], or [AI].

{{
  "startup_name": "Creative, memorable startup name",
  "tagline": "One-line tagline",
  "executive_summary": "250-word executive summary with source references [KB/WEB/AI]",
  "problem_statement": "Clear 2-3 paragraph problem statement with evidence",
  "solution": "Detailed 2-3 paragraph solution with technical and business clarity",
  "value_proposition": "Compelling value proposition backed by market evidence [WEB/KB]",
  "innovation_summary": "What makes this genuinely innovative — cite evidence [KB/WEB/AI]",
  "ceo_validation": "CEO's evidence-based assessment of viability and key success factors",
  "next_steps": ["Actionable step 1", "step 2", "step 3", "step 4", "step 5"],
  "future_scope": ["Future feature or expansion 1", "future scope 2", "future scope 3"],
  "innovation_score": 8
}}
"""
        raw = self._generate(prompt, temperature=0.7)
        synthesis = self._parse_json(raw, {
            "startup_name":   self._extract_name(idea),
            "tagline":        "Transforming the future with AI",
            "executive_summary": raw[:500] if "[DEMO MODE" not in raw else "Demo mode — configure IBM Cloud credentials.",
            "problem_statement": "To be generated with IBM Cloud credentials.",
            "solution":       "To be generated with IBM Cloud credentials.",
            "value_proposition": "AI-powered solution",
            "innovation_summary": "Innovative approach",
            "ceo_validation": "Viable with proper execution",
            "next_steps":     ["Configure IBM Cloud credentials", "Run market validation", "Build MVP"],
            "future_scope":   [],
            "innovation_score": 8,
        })

        # ── Scores ────────────────────────────────────────────────────────────
        scores = {
            "innovation":            int(synthesis.get("innovation_score", 8)),
            "business_feasibility":  int(business.get("business_feasibility_score", 7)),
            "technical_feasibility": int(tech.get("technical_feasibility_score", 8)),
            "market_validation":     int(market.get("market_validation_score", 7)),
            "scalability":           int(tech.get("scalability_score", 8)),
        }
        scores["overall"] = round(sum(scores.values()) / len(scores), 1)

        # ── Aggregate all sources from every agent ────────────────────────────
        all_sources: list[dict] = []
        all_sources.extend(market.get("_sources", []))
        all_sources.extend(tech.get("_sources", []))
        all_sources.extend(business.get("_sources", []))
        all_sources.extend(evidence.get("sources", []))
        # Deduplicate by title+type
        seen: set[str] = set()
        unique_sources: list[dict] = []
        for s in all_sources:
            key = f"{s.get('type','')}-{s.get('title','')}"
            if key not in seen:
                seen.add(key)
                unique_sources.append(s)

        # ── Assemble blueprint ────────────────────────────────────────────────
        blueprint: dict[str, Any] = {
            # Identity
            "startup_name":      synthesis.get("startup_name", "Startup"),
            "tagline":           synthesis.get("tagline", ""),
            "executive_summary": synthesis.get("executive_summary", ""),
            "problem_statement": synthesis.get("problem_statement", ""),
            "solution":          synthesis.get("solution", ""),
            "value_proposition": synthesis.get("value_proposition", ""),
            "innovation_summary":synthesis.get("innovation_summary", ""),
            "ceo_validation":    synthesis.get("ceo_validation", ""),
            "scores":            scores,

            # Market
            "target_audience":              market.get("target_audience", ""),
            "customer_personas":            market.get("customer_personas", []),
            "competitor_analysis":          market.get("competitor_analysis", []),
            "market_opportunity":           market.get("market_opportunity", {}),
            "swot_analysis":                market.get("swot_analysis", {}),
            "usp":                          market.get("usp", ""),
            "industry_trends":              market.get("industry_trends", []),
            "customer_acquisition_channels":market.get("customer_acquisition_channels", []),
            "market_insights":              market.get("market_insights", ""),

            # Technical
            "tech_stack":           tech.get("tech_stack", {}),
            "ai_models":            tech.get("ai_models", []),
            "system_architecture":  tech.get("system_architecture", {}),
            "apis":                 tech.get("apis", []),
            "roadmap":              tech.get("roadmap", []),
            "deployment_strategy":  tech.get("deployment_strategy", ""),
            "mvp_features":         tech.get("mvp_features", []),
            "technical_risks":      tech.get("technical_risks", []),

            # Business
            "business_model_canvas": business.get("business_model_canvas", {}),
            "revenue_model":         business.get("revenue_model", {}),
            "pricing_strategy":      business.get("pricing_strategy", {}),
            "go_to_market":          business.get("go_to_market", {}),
            "funding":               business.get("funding", {}),
            "mvp_budget":            business.get("mvp_budget", {}),
            "risks":                 business.get("risks", []),
            "investor_pitch":        business.get("investor_pitch", ""),
            "financial_projections": business.get("financial_projections", {}),

            # CEO synthesis
            "next_steps":   synthesis.get("next_steps", []),
            "future_scope": synthesis.get("future_scope", []),

            # RAG references
            "references": unique_sources,
            "kb_document_count": kb_count(),

            # Meta
            "_original_idea":      idea,
            "_orchestrate_used":   bool(context.get("_orchestrate_result")),
            "_rag_enabled":        True,
        }

        logger.info(
            "[CEO] Blueprint ready — '%s' | score: %s | sources: %d",
            blueprint["startup_name"], scores["overall"], len(unique_sources),
        )
        return blueprint

    # ── Conversational chat ───────────────────────────────────────────────────

    def chat(self, message: str, history: list[dict]) -> str:
        """
        RAG-enhanced conversational chat.
        Retrieves relevant KB + web context before answering.
        """
        history_text = "\n".join(
            f"{'User' if h['role'] == 'user' else 'Udbhava AI'}: {h['content']}"
            for h in history[-8:]
        )

        # Retrieve evidence relevant to the user's question
        evidence = retrieve(
            query_text=message,
            web_queries=[message],
            force_web=False,   # only web-search if KB is thin
        )
        preamble = build_rag_preamble(evidence, self.name)

        prompt = preamble + f"""
You are Udbhava AI, an expert startup co-founder assistant with access to a knowledge base.

Conversation history:
{history_text}

User's latest message: {message}

Instructions:
- Use retrieved knowledge to give grounded, evidence-based answers.
- Label your answer sources: [KB], [WEB], or [AI].
- Be actionable and concise. If exact data is unavailable, say "Based on available information…"
"""
        return self._generate(prompt, max_tokens=1024, temperature=0.75)

    # ── Utilities ─────────────────────────────────────────────────────────────

    @staticmethod
    def _extract_name(idea: str) -> str:
        words = re.findall(r"\b[A-Z][a-z]+|\b[A-Za-z]{4,}\b", idea)
        return (words[0].title() + "AI") if words else "UdbhavaAI"
