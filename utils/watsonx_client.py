"""
watsonx_client.py
─────────────────
Thin wrapper around ibm-watsonx-ai for Granite model inference.
Handles IAM token retrieval, retry logic, and prompt formatting.
"""

import logging
import time
from typing import Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

from config.settings import (
    IBM_API_KEY,
    WATSONX_URL,
    WATSONX_PROJECT_ID,
    IBM_IAM_URL,
    GRANITE_CHAT_MODEL,
    MAX_TOKENS,
    TEMPERATURE,
    TOP_P,
)

logger = logging.getLogger(__name__)

# ── IAM token cache (avoid hammering the IAM endpoint) ───────────────────────
_iam_token_cache: dict = {"token": None, "expires_at": 0}


def _get_iam_token() -> str:
    """Retrieve (and cache) an IBM Cloud IAM access token."""
    now = time.time()
    if _iam_token_cache["token"] and now < _iam_token_cache["expires_at"] - 30:
        return _iam_token_cache["token"]  # type: ignore[return-value]

    resp = requests.post(
        IBM_IAM_URL,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
            "apikey": IBM_API_KEY,
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    _iam_token_cache["token"] = data["access_token"]
    _iam_token_cache["expires_at"] = now + data.get("expires_in", 3600)
    return data["access_token"]


def _build_client() -> APIClient:
    """Create an authenticated watsonx.ai API client."""
    creds = Credentials(url=WATSONX_URL, api_key=IBM_API_KEY)
    return APIClient(creds)


# ── Main inference function ───────────────────────────────────────────────────

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def generate_text(
    prompt: str,
    model_id: Optional[str] = None,
    max_tokens: int = MAX_TOKENS,
    temperature: float = TEMPERATURE,
    top_p: float = TOP_P,
    system_prompt: Optional[str] = None,
) -> str:
    """
    Send a prompt to a Granite model and return the generated text.

    Args:
        prompt: User prompt / instruction.
        model_id: Override default Granite model ID.
        max_tokens: Maximum tokens to generate.
        temperature: Sampling temperature (0 = deterministic).
        top_p: Nucleus-sampling probability.
        system_prompt: Optional system context prepended to the prompt.

    Returns:
        Generated text string.
    """
    if not IBM_API_KEY or not WATSONX_PROJECT_ID:
        # Return a clearly marked demo response when credentials are absent
        return _demo_response(prompt)

    chosen_model = model_id or GRANITE_CHAT_MODEL

    # Build the full prompt with optional system context
    if system_prompt:
        full_prompt = f"<|system|>\n{system_prompt}\n<|user|>\n{prompt}\n<|assistant|>\n"
    else:
        full_prompt = f"<|user|>\n{prompt}\n<|assistant|>\n"

    params = {
        GenParams.MAX_NEW_TOKENS: max_tokens,
        GenParams.TEMPERATURE: temperature,
        GenParams.TOP_P: top_p,
        GenParams.STOP_SEQUENCES: ["<|user|>", "<|system|>"],
        GenParams.DECODING_METHOD: "sample" if temperature > 0 else "greedy",
    }

    try:
        client = _build_client()
        model = ModelInference(
            model_id=chosen_model,
            api_client=client,
            project_id=WATSONX_PROJECT_ID,
            params=params,
        )
        result = model.generate_text(prompt=full_prompt)
        return result.strip() if result else ""
    except Exception as exc:  # pragma: no cover
        logger.error("watsonx inference error: %s", exc, exc_info=True)
        raise


# ── Demo / fallback response (no credentials) ────────────────────────────────

def _demo_response(prompt: str) -> str:
    """
    Return a structured demo payload so the UI works end-to-end
    even without real IBM Cloud credentials configured.
    """
    return (
        "[DEMO MODE — Configure IBM Cloud credentials in .env to activate live AI]\n\n"
        "This is a placeholder response generated because WATSONX_API_KEY or "
        "WATSONX_PROJECT_ID is not set.\n\n"
        f"Received prompt (truncated): {prompt[:200]}..."
    )
