"""
orchestrate_client.py
──────────────────────
IBM watsonx Orchestrate integration.
Coordinates multi-agent workflows by posting to the Orchestrate REST API.
Falls back to direct sequential agent execution when Orchestrate is disabled.
"""

import logging
from typing import Any

import requests

from config.settings import (
    ORCHESTRATE_API_KEY,
    ORCHESTRATE_INSTANCE_URL,
    ORCHESTRATE_ENABLED,
    AGENT_TIMEOUT,
)

logger = logging.getLogger(__name__)


class OrchestrateClient:
    """Lightweight client for IBM watsonx Orchestrate workflow invocation."""

    BASE_HEADERS = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    def __init__(self) -> None:
        self.enabled = ORCHESTRATE_ENABLED and bool(ORCHESTRATE_API_KEY) and bool(ORCHESTRATE_INSTANCE_URL)
        if self.enabled:
            self.headers = {
                **self.BASE_HEADERS,
                "Authorization": f"Bearer {ORCHESTRATE_API_KEY}",
            }
            logger.info("watsonx Orchestrate: ENABLED — instance %s", ORCHESTRATE_INSTANCE_URL)
        else:
            logger.info("watsonx Orchestrate: DISABLED — using direct agent execution fallback")

    # ── Public API ────────────────────────────────────────────────────────────

    def invoke_startup_workflow(self, idea: str, context: dict) -> dict[str, Any]:
        """
        Invoke the 'startup_blueprint' workflow on Orchestrate.

        Sends the startup idea and optional context; returns the structured
        workflow result or an empty dict on failure / disabled.
        """
        if not self.enabled:
            logger.debug("Orchestrate disabled — skipping workflow invocation")
            return {}

        payload = {
            "input": {
                "startup_idea": idea,
                "context": context,
                "workflow": "startup_blueprint",
            }
        }
        try:
            resp = requests.post(
                f"{ORCHESTRATE_INSTANCE_URL}/v1/workflows/startup_blueprint/invoke",
                json=payload,
                headers=self.headers,
                timeout=AGENT_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()
            logger.info("Orchestrate workflow completed — run_id: %s", data.get("run_id", "n/a"))
            return data
        except requests.exceptions.HTTPError as http_err:
            logger.warning("Orchestrate HTTP error: %s", http_err)
        except requests.exceptions.Timeout:
            logger.warning("Orchestrate request timed out after %ss", AGENT_TIMEOUT)
        except Exception as exc:
            logger.error("Orchestrate unexpected error: %s", exc, exc_info=True)
        return {}

    def list_agents(self) -> list[dict]:
        """Return the list of registered agents in this Orchestrate instance."""
        if not self.enabled:
            return []
        try:
            resp = requests.get(
                f"{ORCHESTRATE_INSTANCE_URL}/v1/agents",
                headers=self.headers,
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json().get("agents", [])
        except Exception as exc:
            logger.warning("Could not list Orchestrate agents: %s", exc)
            return []

    def health_check(self) -> dict:
        """Ping the Orchestrate instance and return a status dict."""
        status = {
            "orchestrate_enabled": self.enabled,
            "instance_url": ORCHESTRATE_INSTANCE_URL if self.enabled else None,
        }
        if not self.enabled:
            return {**status, "status": "disabled"}
        try:
            resp = requests.get(
                f"{ORCHESTRATE_INSTANCE_URL}/v1/health",
                headers=self.headers,
                timeout=10,
            )
            status["status"] = "healthy" if resp.ok else "degraded"
            status["http_code"] = resp.status_code
        except Exception as exc:
            status["status"] = "unreachable"
            status["error"] = str(exc)
        return status


# Module-level singleton
orchestrate = OrchestrateClient()
