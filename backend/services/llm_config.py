"""
Central LLM configuration.

Model names come from environment variables so they can be changed in Railway
without a code change when a provider deprecates a model.
"""

import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

# gemini-1.5-* is shut down and gemini-2.5-flash is deprecated
# (requests to it are rerouted to gemini-3.5-flash-lite since 2026-12-01).
# gemini-3.5-flash-lite is the chosen default: cheapest good option for short briefings.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# The app uses Gemini only; OpenAI (gpt-4o-mini, shutting down 2027-01-14) was removed.


class GeminiModel:
    """
    Thin wrapper over the google-genai SDK that keeps the old
    `model.generate_content(prompt).text` call shape used across the codebase.
    """

    def __init__(self, client, model_name: str):
        self._client = client
        self.model_name = model_name

    def generate_content(self, contents):
        return self._client.models.generate_content(model=self.model_name, contents=contents)


def get_gemini_model(model_name: Optional[str] = None) -> Optional[GeminiModel]:
    """Return a Gemini model wrapper, or None when GEMINI_API_KEY is missing or init fails."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not found - Gemini features disabled")
        return None
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        return GeminiModel(client, model_name or GEMINI_MODEL)
    except Exception as e:
        logger.error(f"Failed to initialize Gemini client: {type(e).__name__}")
        return None
