"""
business_agent.py
─────────────────
Business Strategy Agent — RAG + live search enhanced.

Decision logic:
  1. Query KB for BMC framework, funding guides, GTM strategies, pitch templates.
  2. Web-search for current funding opportunities, accelerators, pricing benchmarks.
  3. Inject evidence → Granite builds a grounded, evidence-based business strategy.
"""

import logging
from typing import Any, Optional

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class BusinessStrategyAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "Business Strategy Agent"

    @property
    def role(self) -> str:
        return (
            "a veteran startup strategist, ex-VC partner, and business model expert who "
            "has helped over 200 startups raise funding and achieve product-market fit. "
            "You always retrieve business frameworks and funding guides before generating strategy."
        )

    def run(self, idea: str, context: Optional[dict] = None) -> dict[str, Any]:
        """
        RAG + web-enhanced business strategy generation.
        Returns structured dict with full business plan + source citations.
        """
        ctx         = context or {}
        market_data = ctx.get("market", {})
        tech_data   = ctx.get("tech", {})
        topic       = idea[:120]

        web_queries = [
            f"startup funding opportunities India {topic} 2024 2025",
            f"accelerator programs {topic} Y Combinator India",
            f"SaaS pricing benchmark {topic} 2024",
            f"government grants startup India {topic}",
            f"go to market strategy {topic} B2B B2C",
        ]

        tech_stack   = tech_data.get('tech_stack', {})
        mvp_features = tech_data.get('mvp_features', [])

        prompt = f"""
You are generating the complete business strategy as the Business Strategy Agent.
Use the RETRIEVED EVIDENCE above — follow the Business Model Canvas framework [KB],
funding guides [KB], and current accelerator/funding opportunities [WEB].

STARTUP IDEA: {idea}
TARGET AUDIENCE: {market_data.get('target_audience', 'general users')}
USP: {market_data.get('usp', 'innovative solution')}
TECH STACK: {tech_stack}
MVP FEATURES: {mvp_features}

Generate an INVESTMENT-READY business strategy. Label sources as [KB], [WEB], or [AI].
Use realistic, evidence-based numbers. When exact data unavailable, say "estimated".

{{
  "business_model_canvas": {{
    "key_partners": ["partner1 [KB/WEB]", "partner2"],
    "key_activities": ["activity1", "activity2"],
    "key_resources": ["resource1", "resource2"],
    "value_propositions": ["proposition1", "proposition2"],
    "customer_relationships": ["relationship1"],
    "channels": ["channel1 [WEB]", "channel2"],
    "customer_segments": ["segment1", "segment2"],
    "cost_structure": ["cost1", "cost2"],
    "revenue_streams": ["stream1 [KB]", "stream2"]
  }},
  "revenue_model": {{
    "primary": "primary revenue model description [KB]",
    "secondary": ["secondary stream 1", "secondary stream 2"],
    "monetisation_timeline": "when revenue starts",
    "unit_economics": {{
      "cac": "Customer Acquisition Cost estimate [AI]",
      "ltv": "Lifetime Value estimate [AI]",
      "ltv_cac_ratio": "ratio",
      "gross_margin": "estimated %"
    }}
  }},
  "pricing_strategy": {{
    "model": "freemium / subscription / usage-based / etc [KB]",
    "tiers": [
      {{"tier": "Free", "price": "$0/month", "features": ["f1", "f2"]}},
      {{"tier": "Pro", "price": "$X/month", "features": ["f1", "f2", "f3"]}},
      {{"tier": "Enterprise", "price": "Custom", "features": ["all + SLA"]}}
    ],
    "rationale": "why this pricing strategy based on market benchmarks [WEB]"
  }},
  "go_to_market": {{
    "launch_strategy": "description of launch approach [KB]",
    "phase_1": "0-3 months activities",
    "phase_2": "3-6 months activities",
    "phase_3": "6-12 months activities",
    "key_channels": ["channel1 [WEB]", "channel2"],
    "partnerships": ["partnership type 1", "partnership type 2"],
    "content_strategy": "content marketing approach"
  }},
  "funding": {{
    "recommendation": "bootstrap / angel / seed / series-A [KB]",
    "target_raise": "$X",
    "use_of_funds": {{
      "product_development": "40%",
      "marketing": "25%",
      "operations": "20%",
      "team": "15%"
    }},
    "investor_type": ["angel investors", "VC firms", "government grants [KB]"],
    "funding_milestones": ["milestone1", "milestone2"],
    "india_specific": ["Startup India SISFS [KB]", "NASSCOM 10000 [WEB]", "T-Hub [WEB]"]
  }},
  "mvp_budget": {{
    "total_estimate": "$X - $Y",
    "breakdown": {{
      "development": "$X",
      "design": "$X",
      "infrastructure": "$X",
      "marketing": "$X",
      "legal_compliance": "$X",
      "miscellaneous": "$X"
    }},
    "runway_months": "X months at $Y/month burn rate [AI]"
  }},
  "risks": [
    {{
      "risk": "risk description",
      "severity": "high/medium/low",
      "mitigation": "evidence-based mitigation strategy"
    }}
  ],
  "investor_pitch": "compelling 3-paragraph elevator pitch: problem (with market data [WEB/KB]), solution (unique insight), ask (funding amount and use)",
  "financial_projections": {{
    "year_1": "revenue estimate and key metrics [AI]",
    "year_2": "revenue estimate and key metrics [AI]",
    "year_3": "revenue estimate and key metrics [AI]"
  }},
  "business_feasibility_score": 8
}}
"""
        raw, sources = self._retrieve_and_generate(
            prompt=prompt,
            query_text=f"business model funding strategy {topic}",
            kb_category=None,          # search across all KB categories
            web_queries=web_queries,
            force_web=True,
            temperature=0.65,
        )

        fallback = {
            "business_model_canvas": {
                "key_partners": [], "key_activities": [], "value_propositions": [],
                "customer_segments": [], "revenue_streams": [], "cost_structure": [],
            },
            "revenue_model": {"primary": "Subscription", "secondary": [], "unit_economics": {}},
            "pricing_strategy": {"model": "Subscription", "tiers": [], "rationale": ""},
            "go_to_market": {"launch_strategy": "TBD", "key_channels": []},
            "funding": {"recommendation": "Seed round", "target_raise": "$500K"},
            "mvp_budget": {"total_estimate": "$50K - $150K", "breakdown": {}},
            "risks": [],
            "investor_pitch": raw,
            "financial_projections": {},
            "business_feasibility_score": 6,
        }
        result = self._parse_json(raw, fallback)
        result["_sources"] = sources
        return result
