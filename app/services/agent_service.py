"""
Agent Service.

Orchestrates the Agentic RAG execution pipeline:
1. Filtered Document Retrieval
2. Intelligent 3-Way Routing (DOCUMENT_ONLY, HYBRID, WEB_ONLY) with LLM Usage Tracking (stage="routing")
3. Dynamic Web Search Fallback (Tavily)
4. Multi-source Context Engineering
5. Grounded LLM Response Generation with LLM Usage Tracking (stage="final_answer") & History Logging
"""

import logging
import uuid
from typing import Optional

from app.prompts.prompt_builder import build_grounded_answer_prompt
from app.schemas.chat_schema import ChatResponse, LLMUsageInfo, SourceChunk, WebSource
from app.services.context_service import ContextService
from app.services.history_service import ChatHistoryStore
from app.services.llm_service import LLMService
from app.services.retrieval_service import FilteredRetrievalService
from app.services.routing_service import RoutingService
from app.services.web_search_service import WebSearchService
from app.utils.exceptions import LLMGenerationError

logger = logging.getLogger(__name__)


class AgenticRagService:
    """Production Agentic RAG Service orchestrating multi-source retrieval & reasoning."""

    def __init__(
        self,
        retrieval_service: FilteredRetrievalService,
        routing_service: RoutingService,
        web_search_service: WebSearchService,
        context_service: ContextService,
        llm_service: LLMService,
        history_store: ChatHistoryStore,
    ) -> None:
        self._retrieval_service = retrieval_service
        self._routing_service = routing_service
        self._web_search_service = web_search_service
        self._context_service = context_service
        self._llm_service = llm_service
        self._history_store = history_store
        self._answer_prompt = build_grounded_answer_prompt()

    def process_chat(
        self,
        question: str,
        session_id: str,
        selected_document_ids: list[str],
        enable_web_search: bool = True,
        user_id: str = "default_user",
        request_id: Optional[str] = None,
    ) -> ChatResponse:
        """Run the full agentic workflow and return a structured ChatResponse with LLM usage tracking analytics.

        Args:
            question: User's prompt question.
            session_id: Chat session ID for chat history.
            selected_document_ids: Document IDs to filter vector search.
            enable_web_search: Toggle for allowing web search fallback.
            user_id: User identifier for analytics.
            request_id: Request tracing ID.

        Returns:
            ChatResponse DTO including answer, sources, and telemetry usage object.
        """
        req_id = request_id or str(uuid.uuid4())
        logger.info(
            "Agentic RAG pipeline started [req_id='%s', user_id='%s', session_id='%s', web_search=%s]",
            req_id,
            user_id,
            session_id,
            enable_web_search,
        )

        all_usages: list[LLMUsageInfo] = []

        # Step 1: Document Retrieval (Filtered by selected_document_ids)
        doc_chunks, doc_sources, retrieval_meta = self._retrieval_service.retrieve(
            query=question,
            selected_document_ids=selected_document_ids,
        )

        # Step 2: Intelligent 3-Way Routing Evaluation (stage="routing")
        routing_decision, routing_usage = self._routing_service.evaluate_route(
            question=question,
            document_chunks=doc_chunks,
            enable_web_search=enable_web_search,
            session_id=session_id,
            user_id=user_id,
            request_id=req_id,
            selected_document_ids=selected_document_ids,
        )

        if routing_usage:
            all_usages.append(LLMUsageInfo(**routing_usage))

        logger.info("Routing decision evaluated as: '%s'", routing_decision)

        web_sources: list[WebSource] = []
        active_doc_chunks = doc_chunks
        active_doc_sources = doc_sources

        # Step 3: Handle 3-Way Route Branches
        if routing_decision == "WEB_ONLY":
            # Question is unrelated to documents -> Skip document context
            active_doc_chunks = []
            active_doc_sources = []
            if enable_web_search:
                web_sources = self._web_search_service.search(query=question)

        elif routing_decision == "HYBRID":
            # Documents partial -> Perform web search & merge
            if enable_web_search:
                web_sources = self._web_search_service.search(query=question)

        elif routing_decision == "DOCUMENT_ONLY":
            # Documents are completely sufficient
            web_sources = []

        # Step 4: Build Hybrid Context
        doc_context_str, web_context_str = self._context_service.build_hybrid_context(
            documents=active_doc_chunks,
            web_sources=web_sources,
        )

        # Step 5: Generate Final Grounded Answer with LLM (stage="final_answer")
        try:
            formatted_answer_prompt = self._answer_prompt.format_messages(
                question=question,
                document_context=doc_context_str,
                web_context=web_context_str,
            )

            result = self._llm_service.invoke(
                prompt=formatted_answer_prompt,
                stage="final_answer",
                user_id=user_id,
                session_id=session_id,
                request_id=req_id,
                document_ids=selected_document_ids,
                web_search_enabled=enable_web_search,
            )

            answer_text = result.content
            final_usage_info = LLMUsageInfo(**result.usage)
            all_usages.append(final_usage_info)

        except Exception as exc:  # noqa: BLE001
            if not isinstance(exc, LLMGenerationError):
                logger.exception("LLM answer generation failed for question: '%s'", question)
                raise LLMGenerationError("Failed to generate answer from LLM") from exc
            raise

        # Step 6: Log Conversation History
        self._history_store.add_message(session_id, question, answer_text)

        # Step 7: Construct Final ChatResponse
        primary_usage = all_usages[-1] if all_usages else None

        return ChatResponse(
            answer=answer_text,
            session_id=session_id,
            routing_decision=routing_decision,
            document_sources=active_doc_sources,
            web_sources=web_sources,
            retrieval_metadata=retrieval_meta,
            usage=primary_usage,
            usages=all_usages,
            sources=active_doc_sources,  # Backwards compatibility
        )
