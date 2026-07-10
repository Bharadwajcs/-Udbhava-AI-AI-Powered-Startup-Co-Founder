"""
market_agent.py
───────────────
Market Research Agent — RAG + live web search enhanced.

Decision logic:
  1. Query KB for market research, industry trends, competitor info.
  2. Run live web searches for competitor names, funding data, trends.
  3. Inject evidence into prompt → Granite generates grounded analysis.
"""

import logging
from typing import Any, Optional

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class MarketResearchAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "Market Research Agent"

    @property
    def role(self) -> str:
        return (
            "a world-class market intelligence expert with 15+ years experience "
            "analysing startup markets, consumer behaviour, and competitive landscapes. "
            "You always ground your analysis in retrieved knowledge and live market data."
        )

    def run(self, idea: str, context: Optional[dict] = None) -> dict[str, Any]:
        """
        RAG + web-enhanced market analysis.
        Returns structured dict with all market research dimensions + source citations.
        """
        # ── Step 1: Retrieve evidence ─────────────────────────────────────────
        # Extract a brief topic string for targeted retrieval
        topic = idea[:120]
        web_queries = [
            f"market size and growth {topic}",
            f"top competitors {topic} 2024 2025",
            f"industry trends {topic} AI startup",
            f"startup funding {topic} India",
        ]

        prompt = f"""
You are analysing the following startup idea as the Market Research Agent.
Use the RETRIEVED EVIDENCE above to ground every statistic and claim.

STARTUP IDEA: {idea}

Generate a COMPLETE, INVESTMENT-READY market analysis in the following JSON structure.
Label each key finding with its source type: [KB], [WEB], or [AI].
Never hallucinate market sizes — use "Based on available information..." when unsure.

{{
  "target_audience": "detailed description of primary target audience",
  "customer_personas": [
    {{
      "name": "Persona Name",
      "age_range": "25-35",
      "occupation": "job title",
      "pain_points": ["pain1", "pain2"],
      "goals": ["goal1", "goal2"],
      "channels": ["channel1", "channel2"]
    }}
  ],
  "market_opportunity": {{
    "tam": "Total Addressable Market size with source label [KB/WEB/AI]",
    "sam": "Serviceable Addressable Market with source label",
    "som": "Serviceable Obtainable Market with source label",
    "growth_rate": "CAGR % with source",
    "market_maturity": "emerging/growing/mature"
  }},
  "competitor_analysis": [
    {{
      "name": "Competitor Name",
      "type": "direct/indirect",
      "strengths": ["s1", "s2"],
      "weaknesses": ["w1", "w2"],
      "market_share": "approx % or estimate",
      "pricing": "pricing model description",
      "differentiation": "how we differ from this competitor"
    }}
  ],
  "swot_analysis": {{
    "strengths": ["s1", "s2", "s3"],
    "weaknesses": ["w1", "w2", "w3"],
    "opportunities": ["o1", "o2", "o3"],
    "threats": ["t1", "t2", "t3"]
  }},
  "industry_trends": ["trend1 [WEB]", "trend2 [KB]", "trend3", "trend4"],
  "usp": "clear, compelling unique selling proposition in one sentence",
  "customer_acquisition_channels": ["channel1", "channel2", "channel3"],
  "market_validation_score": 8,
  "market_insights": "2-3 paragraph strategic market insight citing retrieved evidence"
}}
"""
        raw, sources = self._retrieve_and_generate(
            prompt=prompt,
            query_text=f"market research {topic} industry trends competitors",
            kb_category="market",
            web_queries=web_queries,
            force_web=True,
            temperature=0.6,
        )

        fallback = {
            "target_audience": "To be determined after market research",
            "customer_personas": [],
            "market_opportunity": {"tam": "N/A", "sam": "N/A", "som": "N/A"},
            "competitor_analysis": [],
            "swot_analysis": {"strengths": [], "weaknesses": [], "opportunities": [], "threats": []},
            "industry_trends": [],
            "usp": "Not yet defined",
            "customer_acquisition_channels": [],
            "market_validation_score": 5,
            "market_insights": raw,
        }
        result = self._parse_json(raw, fallback)
        result["_sources"] = sources
        return result
