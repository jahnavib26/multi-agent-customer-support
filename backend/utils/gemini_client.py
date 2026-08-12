"""Gemini LLM factory for the CrewAI agents.

Returns a `crewai.LLM`, which is what `crewai.Agent` accepts for its `llm`
field — a plain client object is rejected by CrewAI's schema validation. The
model id carries a provider prefix (`gemini/...`) so CrewAI selects its Gemini
provider; the prefix is added automatically when the configured name omits it.

That provider calls the `google-genai` SDK directly, which is why `google-genai`
is a declared dependency here: CrewAI itself does not pull it in.

The API key comes from `GEMINI_API_KEY` and the model from `GEMINI_MODEL`.
"""

import logging
import os

from crewai import LLM

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-3-flash-preview"
PROVIDER_PREFIX = "gemini/"


def _qualify(model: str) -> str:
    """Add the LiteLLM provider prefix unless the model id already has one."""
    return model if "/" in model else f"{PROVIDER_PREFIX}{model}"


def create_llm(
    model_name: str | None = None,
    temperature: float | None = None,
    api_key: str | None = None,
) -> LLM:
    """
    Create the Gemini-backed LLM an agent runs on.

    Args:
        model_name: Gemini model id, with or without the `gemini/` prefix.
            Falls back to `GEMINI_MODEL`, then `DEFAULT_MODEL`.
        temperature: Sampling temperature, or None for the model default.
        api_key: Gemini API key. Falls back to `GEMINI_API_KEY`.

    Returns:
        A configured `crewai.LLM`.

    Raises:
        ValueError: If no API key is available.
    """
    gemini_key = api_key or os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Add it to your .env file "
            "(see .env.example) or export it in your shell."
        )

    model = _qualify(model_name or os.getenv("GEMINI_MODEL", DEFAULT_MODEL))
    logger.debug("Initializing Gemini model %s", model)

    kwargs = {"model": model, "api_key": gemini_key}
    if temperature is not None:
        kwargs["temperature"] = temperature

    return LLM(**kwargs)
