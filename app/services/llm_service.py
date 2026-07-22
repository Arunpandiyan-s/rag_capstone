"""
LLM service.

Wraps `ChatGoogleGenerativeAI` (notebook cells 91-93). The API key is
read exclusively from `Settings` (i.e. from the environment / `.env`)
-- it is never hardcoded, unlike the original notebook cell 92.
"""

import logging

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import Settings
from app.utils.exceptions import LLMGenerationError, LLMTimeoutError

logger = logging.getLogger(__name__)


class LLMService:
    """Owns the configured Gemini chat model for the app lifetime."""

    def __init__(self, settings: Settings) -> None:
        logger.info(
            "Initializing LLM '%s' (timeout=%ss)",
            settings.LLM_MODEL,
            settings.LLM_TIMEOUT_SECONDS,
        )
        try:
            self._llm = ChatGoogleGenerativeAI(
                model=settings.LLM_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                google_api_key=settings.GOOGLE_API_KEY,
                timeout=settings.LLM_TIMEOUT_SECONDS,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to initialize Gemini LLM")
            raise LLMGenerationError("Failed to initialize the language model") from exc

    @property
    def llm(self) -> ChatGoogleGenerativeAI:
        """Expose the underlying LangChain chat model for chain composition."""
        return self._llm

    def invoke(self, prompt: str) -> str:
        """Invoke the LLM directly with a fully-formed prompt string.

        Not used by the main RAG chain (which composes the LLM via LCEL
        in `RagService`), but available for standalone use elsewhere.

        Raises:
            LLMTimeoutError: If the call times out.
            LLMGenerationError: For any other failure.
        """
        try:
            result = self._llm.invoke(prompt)
        except TimeoutError as exc:
            logger.exception("LLM call timed out")
            raise LLMTimeoutError("The language model timed out") from exc
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM call failed")
            raise LLMGenerationError("The language model failed to generate a response") from exc

        return result.content if hasattr(result, "content") else str(result)
