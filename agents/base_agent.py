"""
base_agent.py
─────────────
Abstract base class shared by all Udbhava AI agents.

RAG-enhanced:
  • Every agent retrieves relevant documents from the knowledge base BEFORE
    generating any recommendation.
  • When KB evidence is thin, a live web search is triggered automatically.
  • All prompts include a structured evidence preamble so the LLM can ground
    its reasoning in retrieved facts.
  • Every agent result carries a `_sources` list for full citation traceability.
"""

import json
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Optional

from utils.watsonx_client import generate_text
from utils.retriever import retrieve, build_rag_preamble
from config.settings import AGENT_INSTRUCTIONS, MAX_TOKENS, TEMPERATURE

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract RAG-enhanced base for all Udbhava AI co-founder agents.

    Subclasses must implement:
        - name  (str property)
        - role  (str property)
        - run(idea, context) → dict
    """

    # ── Identity ──────────────────────────────────────────────────────────────

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable agent name."""
        ...

    @property
    @abstractmethod
    def role(self) -> str:
        """One-line role description."""
        ...

    @property
    def system_prompt(self) -> str:
        """Build the system prompt from AGENT_INSTRUCTIONS."""
        instr   = AGENT_INSTRUCTIONS
        safety  = "\n".join(f"- {r}" for r in instr.get("safety_policies", []))
        rules   = "\n".join(f"- {r}" for r in instr.get("business_rules", []))
        return (
            f"You are {self.name}, {self.role}.\n\n"
            f"Personality: {instr['personality']}.\n"
            f"Tone: {instr['response_tone']}.\n"
            f"Specialization: {instr['business_specialization']}.\n"
            f"AI Reasoning Depth: {instr['ai_reasoning_depth']}.\n"
            f"Innovation Level: {instr['innovation_level']}.\n\n"
            f"Business Rules:\n{rules}\n\n"
            f"Safety Policies:\n{safety}\n\n"
            "IMPORTANT — RAG Instructions:\n"
            "  1. Always use the retrieved knowledge provided in the prompt.\n"
            "  2. Never hallucinate statistics — if exact data is unavailable, "
            "say 'Based on available information…' or 'This is an estimated recommendation.'\n"
            "  3. Clearly distinguish between: [KB] retrieved knowledge, "
            "[WEB] live web data, and [AI] your own recommendations.\n"
            "  4. Always respond in valid, parseable JSON unless explicitly asked otherwise.\n"
            "  5. Be comprehensive, data-driven, and investment-ready."
        )

    # ── Abstract method ───────────────────────────────────────────────────────

    @abstractmethod
    def run(self, idea: str, context: Optional[dict] = None) -> dict[str, Any]:
        """Execute the agent's task and return a structured result dict."""
        ...

    # ── RAG-enhanced generation ───────────────────────────────────────────────

    def _retrieve_and_generate(
        self,
        prompt: str,
        query_text: str,
        kb_category: Optional[str] = None,
        web_queries: Optional[list[str]] = None,
        force_web: bool = False,
        max_tokens: int = MAX_TOKENS,
        temperature: float = TEMPERATURE,
    ) -> tuple[str, list[dict]]:
        """
        Retrieve evidence then generate a response grounded in that evidence.

        Returns:
            (raw_llm_response, sources_list)
        """
        # Step 1 — Retrieve
        evidence = retrieve(
            query_text=query_text,
            category=kb_category,
            web_queries=web_queries,
            force_web=force_web,
        )
        sources = evidence.get("sources", [])

        # Step 2 — Prepend evidence preamble to the prompt
        preamble    = build_rag_preamble(evidence, self.name)
        full_prompt = preamble + prompt if preamble else prompt

        # Step 3 — Log evidence summary
        kb_count  = len(evidence.get("kb_hits", []))
        web_count = len(evidence.get("web_hits", []))
        logger.info(
            "[%s] RAG: %d KB hits, %d web hits → generating…",
            self.name, kb_count, web_count,
        )

        # Step 4 — LLM call
        raw = generate_text(
            prompt=full_prompt,
            system_prompt=self.system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return raw, sources

    def _generate(
        self,
        prompt: str,
        max_tokens: int = MAX_TOKENS,
        temperature: float = TEMPERATURE,
    ) -> str:
        """Plain LLM call without RAG (used for synthesis steps)."""
        logger.info("[%s] Generating (no RAG)…", self.name)
        return generate_text(
            prompt=prompt,
            system_prompt=self.system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    # ── JSON parsing ──────────────────────────────────────────────────────────

    def _parse_json(self, raw: str, fallback: dict) -> dict:
        """
        Extract and parse the first JSON object found in *raw*.
        Falls back to *fallback* dict if parsing fails.
        """
        cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`")
        match   = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("[%s] JSON parse failed — using fallback.", self.name)
            return {**fallback, "_raw_response": raw, "_parse_error": True}

    def _list_from_text(self, text: str) -> list[str]:
        """Convert a numbered / bulleted text block into a clean Python list."""
        items = []
        for line in text.splitlines():
            line = re.sub(r"^[\d\.\-\*•]+\s*", "", line).strip()
            if line:
                items.append(line)
        return items
