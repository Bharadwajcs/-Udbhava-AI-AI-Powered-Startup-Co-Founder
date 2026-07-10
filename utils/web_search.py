"""
web_search.py
─────────────
Live web search for Udbhava AI agents.
Uses DuckDuckGo (no API key required) as the primary search backend.

Results are normalised into a consistent structure:
    {"title": str, "url": str, "snippet": str, "source": str}

Trusted domains get priority in ranking.
"""

import logging
import re
from typing import Any

from config.settings import WEB_SEARCH_MAX_RESULTS, WEB_SEARCH_ENABLED

logger = logging.getLogger(__name__)

# ── Trusted source domains (boost in ranking) ─────────────────────────────────
TRUSTED_DOMAINS: list[str] = [
    "startupindia.gov.in",
    "ycombinator.com",
    "techcrunch.com",
    "crunchbase.com",
    "gartner.com",
    "mckinsey.com",
    "ibm.com",
    "developers.google.com",
    "learn.microsoft.com",
    "docs.aws.amazon.com",
    "github.com",
    "arxiv.org",
    "forbes.com",
    "hbr.org",
    "economist.com",
    "sequoiacap.com",
    "a16z.com",
    "nasscom.in",
    "cbinsights.com",
    "statista.com",
    "productboard.com",
    "martechalliance.com",
]

# ── Untrusted / low-quality domains to skip ───────────────────────────────────
BLOCKED_DOMAINS: list[str] = [
    "quora.com",
    "reddit.com",
    "yahoo.answers",
    "answers.com",
    "ask.com",
]


def _is_trusted(url: str) -> bool:
    return any(d in url for d in TRUSTED_DOMAINS)


def _is_blocked(url: str) -> bool:
    return any(d in url for d in BLOCKED_DOMAINS)


def _extract_domain(url: str) -> str:
    match = re.search(r"https?://(?:www\.)?([^/]+)", url)
    return match.group(1) if match else url


def _rank_results(results: list[dict]) -> list[dict]:
    """Boost trusted sources; demote blocked ones; sort by composite score."""
    scored = []
    for r in results:
        url = r.get("url", "")
        base_score = r.get("_score", 0.5)
        if _is_blocked(url):
            continue
        if _is_trusted(url):
            base_score += 0.3
        scored.append({**r, "_score": base_score})
    scored.sort(key=lambda x: x.get("_score", 0), reverse=True)
    return scored


# ── Main search function ──────────────────────────────────────────────────────

def web_search(query: str, max_results: int = WEB_SEARCH_MAX_RESULTS) -> list[dict[str, Any]]:
    """
    Perform a live web search using DuckDuckGo.

    Args:
        query:       Search query string.
        max_results: Maximum number of results to return.

    Returns:
        List of result dicts:
        [{"title": str, "url": str, "snippet": str, "source": str, "trusted": bool}]
    """
    if not WEB_SEARCH_ENABLED:
        logger.debug("[WebSearch] Disabled — skipping search for: %s", query)
        return []

    try:
        from duckduckgo_search import DDGS
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results * 2):  # fetch extra, filter below
                url = r.get("href", r.get("url", ""))
                if _is_blocked(url):
                    continue
                results.append({
                    "title":   r.get("title", ""),
                    "url":     url,
                    "snippet": r.get("body", r.get("snippet", "")),
                    "source":  _extract_domain(url),
                    "trusted": _is_trusted(url),
                    "_score":  0.5,
                })
        ranked = _rank_results(results)[:max_results]
        # Strip internal score key
        for r in ranked:
            r.pop("_score", None)
        logger.info("[WebSearch] '%s' → %d results", query[:60], len(ranked))
        return ranked

    except ImportError:
        logger.warning("[WebSearch] duckduckgo-search not installed.")
        return []
    except Exception as exc:
        logger.warning("[WebSearch] Search error for '%s': %s", query[:60], exc)
        return []


def format_search_context(results: list[dict], max_chars: int = 2000) -> str:
    """
    Format web search results into a compact text block for prompt injection.
    Truncates to max_chars to avoid token overflow.
    """
    if not results:
        return ""
    lines = ["[WEB SEARCH RESULTS]"]
    total = 0
    for i, r in enumerate(results, 1):
        snippet = r.get("snippet", "")[:300]
        line = f"{i}. [{r['source']}] {r['title']}\n   {snippet}\n   URL: {r['url']}"
        if total + len(line) > max_chars:
            break
        lines.append(line)
        total += len(line)
    return "\n".join(lines)


def multi_search(queries: list[str], max_per_query: int = 3) -> list[dict[str, Any]]:
    """
    Run multiple search queries and deduplicate results by URL.

    Useful for agents that need to search for multiple sub-topics.
    """
    seen_urls: set[str] = set()
    combined: list[dict] = []
    for q in queries:
        for r in web_search(q, max_results=max_per_query):
            url = r.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                combined.append(r)
    return combined
