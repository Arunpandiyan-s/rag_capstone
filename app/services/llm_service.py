"""
LLM Service.

Wraps ChatGoogleGenerativeAI and routes every LLM invocation through UsageTracker.
Never calls Gemini directly without tracking usage metrics.
"""

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple, Union

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import Settings
from app.services.usage_tracker import UsageTracker
from app.utils.exceptions import LLMGenerationError, LLMTimeoutError

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    """Encapsulates the LLM text output and associated usage telemetry."""

    content: str
    usage: Dict[str, Any]


class LLMService:
    """Owns the Gemini LLM client and routes invocations through UsageTracker."""

    def __init__(self, settings: Settings, usage_tracker: Optional[UsageTracker] = None) -> None:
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
            self._usage_tracker = usage_tracker or UsageTracker(settings)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to initialize Gemini LLM")
            raise LLMGenerationError("Failed to initialize the language model") from exc

    @property
    def llm(self) -> ChatGoogleGenerativeAI:
        """Expose the underlying model if needed by legacy LCEL chains."""
        return self._llm

    @property
    def usage_tracker(self) -> UsageTracker:
        """Expose the usage tracker service."""
        return self._usage_tracker

    def invoke(
        self,
        prompt: Union[str, Any],
        stage: str = "general",
        user_id: str = "default_user",
        session_id: str = "default_session",
        request_id: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        web_search_enabled: bool = False,
    ) -> LLMResult:
        """Route every LLM invocation through UsageTracker.

        Args:
            prompt: Prompt string, prompt value, or structured message list.
            stage: Pipeline stage name ('routing', 'final_answer', etc.).
            user_id: User identifier.
            session_id: Session identifier.
            request_id: Request tracing ID.
            document_ids: List of document IDs involved.
            web_search_enabled: Whether web search was enabled.

        Returns:
            LLMResult containing the output text content and detailed usage stats dict.
        """
        try:
            raw_response, usage_dict = self._usage_tracker.track_and_invoke(
                llm=self._llm,
                input_data=prompt,
                stage=stage,
                user_id=user_id,
                session_id=session_id,
                request_id=request_id,
                document_ids=document_ids,
                web_search_enabled=web_search_enabled,
            )
            content = raw_response.content if hasattr(raw_response, "content") else str(raw_response)
            return LLMResult(content=content, usage=usage_dict)

        except TimeoutError as exc:
            logger.exception("LLM call timed out for stage '%s'", stage)
            raise LLMTimeoutError("The language model timed out") from exc
        except Exception as exc:  # noqa: BLE001
            if not isinstance(exc, (LLMTimeoutError, LLMGenerationError)):
                logger.exception("LLM call failed for stage '%s'", stage)
                raise LLMGenerationError("The language model failed to generate a response") from exc
            raise
