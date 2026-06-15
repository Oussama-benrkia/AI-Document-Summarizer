"""
gemini_service.py — Singleton factory for the ChatGoogleGenerativeAI LLM.

The instance is created lazily on first use and cached for the application lifetime.
Configuration is read from environment variables (loaded by main.py via python-dotenv).
"""

from __future__ import annotations

import logging
import os

from langchain_google_genai import ChatGoogleGenerativeAI

logger = logging.getLogger(__name__)

_llm_instance: ChatGoogleGenerativeAI | None = None


class MissingAPIKeyError(Exception):
    """Raised when GOOGLE_API_KEY is absent from the environment."""


def get_llm() -> ChatGoogleGenerativeAI:
    """
    Return a cached ChatGoogleGenerativeAI instance.

    Environment variables consumed:
      GOOGLE_API_KEY  — required; your Gemini API key
      GEMINI_MODEL    — optional; defaults to 'gemini-2.5-flash'

    Returns:
        A configured, ready-to-use ChatGoogleGenerativeAI instance.

    Raises:
        MissingAPIKeyError: If GOOGLE_API_KEY is not set or is blank.
    """
    global _llm_instance

    if _llm_instance is not None:
        return _llm_instance

    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise MissingAPIKeyError(
            "GOOGLE_API_KEY is not configured. "
            "Add it to your .env file and restart the server."
        )

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    logger.info("Initializing Gemini LLM: model=%s", model_name)

    _llm_instance = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        temperature=0.3,
        max_output_tokens=2048,
        max_retries=3,
    )

    logger.info("Gemini LLM initialized successfully.")
    return _llm_instance


def reset_llm() -> None:
    """Clear the cached LLM instance (useful for testing or key rotation)."""
    global _llm_instance
    _llm_instance = None
