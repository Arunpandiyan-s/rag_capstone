"""
Routing Service.

Evaluates retrieved document context against the user question using Gemini LLM
to determine the 3-way routing decision: DOCUMENT_ONLY, HYBRID, or WEB_ONLY.
"""

import logging
from typing import Literal

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.prompts.routing_prompt import build_routing_prompt
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

RouteDecision = Literal["DOCUMENT_ONLY", "HYBRID", "WEB_ONLY"]


class RoutingService:
    """Intelligent Routing Agent evaluating retrieval context for routing decisions."""

    def __init__(self, llm_service: LLMService, prompt: ChatPromptTemplate | None = None) -> None:
        self._llm = llm_service.llm
        self._prompt = prompt or build_routing_prompt()
        self._chain = self._prompt | self._llm | StrOutputParser()

    def evaluate_route(
        self,
        question: str,
        document_chunks: list[Document],
        enable_web_search: bool = True,
    ) -> RouteDecision:
        """Evaluate the question and retrieved chunks to pick a 3-way route.

        Args:
            question: The user's input question.
            document_chunks: List of retrieved document chunks.
            enable_web_search: User toggle for enabling web search fallback.

        Returns:
            One of 'DOCUMENT_ONLY', 'HYBRID', or 'WEB_ONLY'.
        """
        # Edge Case 1: Web search is disabled by the user -> Must remain DOCUMENT_ONLY
        if not enable_web_search:
            logger.info("Web search disabled by user. Defaulting route to DOCUMENT_ONLY.")
            return "DOCUMENT_ONLY"

        # Edge Case 2: No documents retrieved at all -> WEB_ONLY
        if not document_chunks:
            logger.info("No document chunks retrieved. Route set to WEB_ONLY.")
            return "WEB_ONLY"

        # Format context for prompt
        formatted_chunks = []
        for idx, doc in enumerate(document_chunks, 1):
            source = doc.metadata.get("file_name", "Document")
            page = doc.metadata.get("page_number", "N/A")
            formatted_chunks.append(f"[{idx}] Source: {source} (Page {page})\nContent: {doc.page_content}")

        context_str = "\n\n".join(formatted_chunks)

        try:
            raw_response = self._chain.invoke({"question": question, "context": context_str})
            cleaned_response = raw_response.strip().upper()

            logger.info("Raw routing LLM decision: '%s'", cleaned_response)

            if "DOCUMENT_ONLY" in cleaned_response:
                return "DOCUMENT_ONLY"
            elif "WEB_ONLY" in cleaned_response:
                return "WEB_ONLY"
            elif "HYBRID" in cleaned_response:
                return "HYBRID"
            else:
                logger.warning("Unrecognized routing output '%s'. Defaulting to HYBRID.", cleaned_response)
                return "HYBRID"

        except Exception as exc:
            logger.exception("Routing decision LLM call failed. Defaulting to DOCUMENT_ONLY.")
            return "DOCUMENT_ONLY"
