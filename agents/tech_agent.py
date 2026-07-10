"""
tech_agent.py
─────────────
Technical Architect Agent — RAG + live documentation search enhanced.

Decision logic:
  1. Query KB for architecture patterns, IBM docs, best practices.
  2. Web-search for latest framework versions, open-source tools, APIs.
  3. Inject evidence → Granite designs a grounded, current tech stack.
"""

import logging
from typing import Any, Optional

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class TechnicalArchitectAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "Technical Architect Agent"

    @property
    def role(self) -> str:
        return (
            "a senior software architect and CTO with deep expertise in cloud-native systems, "
            "AI/ML platforms, microservices, and scalable startup architectures. "
            "You always retrieve official documentation before recommending any technology."
        )

    def run(self, idea: str, context: Optional[dict] = None) -> dict[str, Any]:
        """
        RAG + web-enhanced technical architecture design.
        Returns structured dict with all technical recommendations + source citations.
        """
        ctx         = context or {}
        market_data = ctx.get("market", {})
        topic       = idea[:120]

        web_queries = [
            f"best tech stack for {topic} 2024 2025",
            f"IBM watsonx AI API documentation {topic}",
            f"open source tools {topic} startup architecture",
            f"cloud deployment IBM Code Engine Kubernetes {topic}",
        ]

        prompt = f"""
You are designing the complete technical architecture as the Technical Architect Agent.
Use the RETRIEVED EVIDENCE above — prefer official IBM docs, GitHub repos, and architecture guides.

STARTUP IDEA: {idea}
TARGET AUDIENCE: {market_data.get('target_audience', 'general users')}
USP: {market_data.get('usp', 'innovative solution')}

Generate a COMPREHENSIVE technical blueprint. Label sources as [KB], [WEB], or [AI].
Prefer IBM Cloud services. Recommend IBM Granite models where AI is needed.

{{
  "tech_stack": {{
    "frontend": ["technology1", "technology2"],
    "backend": ["technology1", "technology2"],
    "database": ["primary_db", "cache_layer", "search_engine"],
    "mobile": ["react_native_or_flutter_etc"],
    "devops": ["docker", "kubernetes", "ci_cd_tools"],
    "cloud": ["ibm_cloud_services", "other_services"],
    "monitoring": ["logging", "apm", "alerting"],
    "vector_db": ["chromadb_or_pinecone_for_RAG"]
  }},
  "ai_models": [
    {{
      "model_name": "IBM Granite 3.3",
      "provider": "IBM watsonx.ai",
      "use_case": "core NLP and reasoning",
      "justification": "why this model [KB/WEB/AI]"
    }}
  ],
  "system_architecture": {{
    "pattern": "microservices / event-driven / monolith",
    "components": [
      {{
        "name": "component name",
        "responsibility": "what it does",
        "technology": "tech used"
      }}
    ],
    "data_flow": "description of how data flows through the system",
    "scalability_approach": "how the system scales [KB/WEB/AI]",
    "security_approach": "authentication, authorisation, encryption strategy"
  }},
  "apis": ["API1 — purpose [WEB]", "API2 — purpose"],
  "integrations": ["integration1", "integration2"],
  "roadmap": [
    {{
      "phase": "Phase 1 — MVP",
      "duration": "0-3 months",
      "deliverables": ["feature1", "feature2", "feature3"],
      "team_size": "2-3 engineers",
      "milestone": "key milestone description"
    }},
    {{
      "phase": "Phase 2 — Growth",
      "duration": "3-6 months",
      "deliverables": ["feature4", "feature5"],
      "team_size": "4-6 engineers",
      "milestone": "key milestone description"
    }},
    {{
      "phase": "Phase 3 — Scale",
      "duration": "6-12 months",
      "deliverables": ["feature6", "feature7"],
      "team_size": "8-12 engineers",
      "milestone": "key milestone description"
    }}
  ],
  "deployment_strategy": "deployment approach with IBM Cloud services [KB]",
  "mvp_features": ["feature1", "feature2", "feature3", "feature4"],
  "technical_risks": ["risk1 with mitigation", "risk2 with mitigation"],
  "technical_feasibility_score": 8
}}
"""
        raw, sources = self._retrieve_and_generate(
            prompt=prompt,
            query_text=f"technical architecture cloud AI stack {topic}",
            kb_category="technical",
            web_queries=web_queries,
            force_web=True,
            temperature=0.5,
        )

        fallback = {
            "tech_stack": {
                "frontend": ["React.js"],
                "backend": ["Python Flask"],
                "database": ["PostgreSQL", "ChromaDB"],
                "devops": ["Docker", "GitHub Actions"],
                "cloud": ["IBM Cloud Code Engine"],
                "vector_db": ["ChromaDB"],
            },
            "ai_models": [{"model_name": "IBM Granite 3.3", "provider": "IBM watsonx.ai", "use_case": "NLP"}],
            "system_architecture": {"pattern": "microservices", "components": [], "data_flow": "TBD"},
            "apis": [],
            "roadmap": [],
            "deployment_strategy": "IBM Cloud Code Engine",
            "mvp_features": [],
            "technical_risks": [],
            "technical_feasibility_score": 7,
        }
        result = self._parse_json(raw, fallback)
        result["_sources"] = sources
        return result
