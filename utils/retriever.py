"""
retriever.py
────────────
RAG Retriever — the central intelligence for evidence-based generation.

Decision logic per agent request:
  Step 1 → Query knowledge base (always)
  Step 2 → If KB results are thin (<2 hits above threshold), run web search
  Step 3 → Merge, deduplicate, and rank all evidence
  Step 4 → Return structured context + source list for prompt injection
"""

import logging
from typing import Any

from utils.knowledge_base import query as kb_query
from utils.web_search import web_search, format_search_context

from config.settings import KB_TOP_K, KB_RELEVANCE_THRESHOLD, WEB_SEARCH_ENABLED

logger = logging.getLogger(__name__)


# ── Main retrieval function ───────────────────────────────────────────────────

def retrieve(
    query_text: str,
    category: str | None = None,
    web_queries: list[str] | None = None,
    force_web: bool = False,
) -> dict[str, Any]:
    """
    Retrieve evidence from both the knowledge base and live web.

    Args:
        query_text:  Primary semantic query for the KB.
        category:    Optional KB category filter (e.g. "market", "technical").
        web_queries: Additional specific queries to send to web search.
                     If None, derived automatically from query_text.
        force_web:   Always run web search regardless of KB hit count.

    Returns:
        {
          "kb_hits":       list of KB result dicts,
          "web_hits":      list of web result dicts,
          "kb_context":    formatted KB text for prompt injection,
          "web_context":   formatted web text for prompt injection,
          "combined_context": merged context string,
          "sources":       deduplicated source list for citations,
          "used_web":      bool — whether web search was triggered,
        }
    """
    # ── Step 1: Knowledge Base ────────────────────────────────────────────────
    kb_hits = kb_query(query_text, n_results=KB_TOP_K, category_filter=category)
    relevant_kb = [h for h in kb_hits if h["score"] >= KB_RELEVANCE_THRESHOLD]
    logger.info("[Retriever] KB '%s' → %d hits (%d relevant)", query_text[:50], len(kb_hits), len(relevant_kb))

    # ── Step 2: Web Search (when KB is thin or forced) ────────────────────────
    web_hits: list[dict] = []
    used_web = False

    should_search = force_web or (WEB_SEARCH_ENABLED and len(relevant_kb) < 2)
    if should_search:
        queries = web_queries or [query_text]
        for q in queries[:3]:   # cap at 3 web queries per retrieve call
            hits = web_search(q, max_results=4)
            web_hits.extend(hits)
        # Deduplicate by URL
        seen: set[str] = set()
        deduped: list[dict] = []
        for h in web_hits:
            url = h.get("url", "")
            if url not in seen:
                seen.add(url)
                deduped.append(h)
        web_hits = deduped
        used_web = bool(web_hits)
        logger.info("[Retriever] Web search for '%s' → %d results", query_text[:50], len(web_hits))

    # ── Step 3: Format context blocks for prompt injection ────────────────────
    kb_context = _format_kb_context(relevant_kb) if relevant_kb else ""
    web_context = format_search_context(web_hits) if web_hits else ""

    combined_parts = []
    if kb_context:
        combined_parts.append(kb_context)
    if web_context:
        combined_parts.append(web_context)
    combined_context = "\n\n".join(combined_parts)

    # ── Step 4: Build source citation list ────────────────────────────────────
    sources: list[dict] = []
    for h in relevant_kb:
        sources.append({
            "title":    h["source"],
            "type":     "knowledge_base",
            "category": h["category"],
            "score":    h["score"],
        })
    for h in web_hits[:5]:
        sources.append({
            "title":   h.get("title", h.get("source", "Web")),
            "url":     h.get("url", ""),
            "type":    "web_search",
            "trusted": h.get("trusted", False),
        })

    return {
        "kb_hits":          relevant_kb,
        "web_hits":         web_hits,
        "kb_context":       kb_context,
        "web_context":      web_context,
        "combined_context": combined_context,
        "sources":          sources,
        "used_web":         used_web,
    }


# ── Prompt injection helper ───────────────────────────────────────────────────

def build_rag_preamble(evidence: dict, agent_name: str = "") -> str:
    """
    Build the evidence preamble to prepend to every agent prompt.
    Clearly labels KB vs web sources so the LLM can distinguish them.
    """
    ctx = evidence.get("combined_context", "")
    if not ctx:
        return ""

    prefix = f"[{agent_name} — Retrieved Evidence]\n" if agent_name else "[Retrieved Evidence]\n"
    note = (
        "Use the following retrieved knowledge to ground your response. "
        "Clearly distinguish between knowledge-base facts, live web data, "
        "and your own AI-generated recommendations.\n\n"
    )
    return prefix + note + ctx + "\n\n[END OF RETRIEVED EVIDENCE]\n\n"


# ── Format helpers ────────────────────────────────────────────────────────────

def _format_kb_context(hits: list[dict], max_chars: int = 2500) -> str:
    if not hits:
        return ""
    lines = ["[KNOWLEDGE BASE — Retrieved Documents]"]
    total = 0
    for i, h in enumerate(hits, 1):
        line = f"{i}. [{h['category'].upper()}] {h['source']} (relevance: {h['score']:.2f})\n   {h['text'][:400]}"
        if total + len(line) > max_chars:
            break
        lines.append(line)
        total += len(line)
    return "\n\n".join(lines)
