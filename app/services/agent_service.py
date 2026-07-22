"""
Agent Service.

Orchestrates the Agentic RAG execution pipeline:
1. Filtered Document Retrieval
2. Intelligent 3-Way Routing (DOCUMENT_ONLY, HYBRID, WEB_ONLY)
3. Dynamic Web Search Fallback (Tavily)
4. Multi-source Context Engineering
5. Grounded LLM Response Generation & History Logging
"""

import logging

from langchain_core.output_parsers import StrOutputParser

from app.prompts.prompt_builder import build_grounded_answer_prompt
from app.schemas.chat_schema import ChatResponse, SourceChunk, WebSource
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
        self._llm = llm_service.llm
        self._history_store = history_store
        self._answer_prompt = build_grounded_answer_prompt()
        self._chain = self._answer_prompt | self._llm | StrOutputParser()

    def process_chat(
        self,
        question: str,
        session_id: str,
        selected_document_ids: list[str],
        enable_web_search: bool = True,
    ) -> ChatResponse:
        """Run the full agentic workflow and return a structured ChatResponse.

        Args:
            question: User's prompt question.
            session_id: Chat session ID for chat history.
            selected_document_ids: Document IDs to filter vector search.
            enable_web_search: Toggle for allowing web search fallback.

        Returns:
            ChatResponse DTO.
        """
        logger.info(
            "Agentic RAG pipeline started for session_id='%s', question='%s', selected_docs=%s, web_search=%s",
            session_id,
            question,
            selected_document_ids,
            enable_web_search,
        )

        # Step 1: Document Retrieval (Filtered by selected_document_ids)
        doc_chunks, doc_sources, retrieval_meta = self._retrieval_service.retrieve(
            query=question,
            selected_document_ids=selected_document_ids,
        )

        # Step 2: Intelligent 3-Way Routing Evaluation
        routing_decision = self._routing_service.evaluate_route(
            question=question,
            document_chunks=doc_chunks,
            enable_web_search=enable_web_search,
        )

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

        # Step 5: Generate Final Grounded Answer with LLM
        try:
            answer_text = self._chain.invoke(
                {
                    "question": question,
                    "document_context": doc_context_str,
                    "web_context": web_context_str,
                }
            )
        except Exception as exc:
            logger.exception("LLM answer generation failed for question: '%s'", question)
            raise LLMGenerationError("Failed to generate answer from LLM") from exc

        # Step 6: Log Conversation History
        self._history_store.add_message(session_id, question, answer_text)

        # Step 7: Construct Final ChatResponse
        return ChatResponse(
            answer=answer_text,
            session_id=session_id,
            routing_decision=routing_decision,
            document_sources=active_doc_sources,
            web_sources=web_sources,
            retrieval_metadata=retrieval_meta,
            sources=active_doc_sources,  # Backwards compatibility
        )
