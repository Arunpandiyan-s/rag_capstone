"""
Routing Service.

Evaluates retrieved document context against the user question using Gemini LLM
to determine the 3-way routing decision: DOCUMENT_ONLY, HYBRID, or WEB_ONLY.
Routes every invocation through LLMService with stage="routing".
"""

import logging
from typing import Any, Dict, Literal, Optional, Tuple

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate

from app.prompts.routing_prompt import build_routing_prompt
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

RouteDecision = Literal["DOCUMENT_ONLY", "HYBRID", "WEB_ONLY"]


class RoutingService:
    """Intelligent Routing Agent evaluating retrieval context for routing decisions."""

    def __init__(self, llm_service: LLMService, prompt: ChatPromptTemplate | None = None) -> None:
        self._llm_service = llm_service
        self._prompt = prompt or build_routing_prompt()

    def evaluate_route(
        self,
        question: str,
        document_chunks: list[Document],
        enable_web_search: bool = True,
        session_id: str = "default_session",
        user_id: str = "default_user",
        request_id: Optional[str] = None,
        selected_document_ids: Optional[list[str]] = None,
    ) -> Tuple[RouteDecision, Optional[Dict[str, Any]]]:
        """Evaluate the question and retrieved chunks to pick a 3-way route.

        Args:
            question: The user's input question.
            document_chunks: List of retrieved document chunks.
            enable_web_search: User toggle for enabling web search fallback.
            session_id: Session ID for tracing and usage tracking.
            user_id: User ID for usage tracking.
            request_id: Tracing ID for request tracking.
            selected_document_ids: Filter document IDs.

        Returns:
            Tuple of (RouteDecision, usage_dict_or_None).
        """
        # Edge Case 1: Web search is disabled by the user -> Must remain DOCUMENT_ONLY
        if not enable_web_search:
            logger.info("Web search disabled by user. Defaulting route to DOCUMENT_ONLY.")
            return "DOCUMENT_ONLY", None

        # Edge Case 2: No documents retrieved at all -> WEB_ONLY
        if not document_chunks:
            logger.info("No document chunks retrieved. Route set to WEB_ONLY.")
            return "WEB_ONLY", None

        # Format context for prompt
        formatted_chunks = []
        for idx, doc in enumerate(document_chunks, 1):
            source = doc.metadata.get("file_name", "Document")
            page = doc.metadata.get("page_number", "N/A")
            formatted_chunks.append(f"[{idx}] Source: {source} (Page {page})\nContent: {doc.page_content}")

        context_str = "\n\n".join(formatted_chunks)

        try:
            formatted_prompt = self._prompt.format_messages(question=question, context=context_str)

            # Route call through LLMService with stage="routing"
            result = self._llm_service.invoke(
                prompt=formatted_prompt,
                stage="routing",
                user_id=user_id,
                session_id=session_id,
                request_id=request_id,
                document_ids=selected_document_ids,
                web_search_enabled=enable_web_search,
            )

            cleaned_response = result.content.strip().upper()
            logger.info("Raw routing LLM decision: '%s'", cleaned_response)

            decision: RouteDecision = "HYBRID"
            if "DOCUMENT_ONLY" in cleaned_response:
                decision = "DOCUMENT_ONLY"
            elif "WEB_ONLY" in cleaned_response:
                decision = "WEB_ONLY"
            elif "HYBRID" in cleaned_response:
                decision = "HYBRID"
            else:
                logger.warning("Unrecognized routing output '%s'. Defaulting to HYBRID.", cleaned_response)
                decision = "HYBRID"

            return decision, result.usage

        except Exception as exc:  # noqa: BLE001
            logger.exception("Routing decision LLM call failed. Defaulting to DOCUMENT_ONLY.")
            return "DOCUMENT_ONLY", None
