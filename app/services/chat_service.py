"""
Chat Service.

High-level domain service providing an entry point for chat interaction requests.
Delegates execution to the `AgenticRagService`.
"""

import logging

from app.schemas.chat_schema import ChatRequest, ChatResponse
from app.services.agent_service import AgenticRagService

logger = logging.getLogger(__name__)


class ChatService:
    """Entry point service for handling user chat questions."""

    def __init__(self, agentic_rag_service: AgenticRagService) -> None:
        self._agentic_rag_service = agentic_rag_service

    def answer_question(self, request: ChatRequest) -> ChatResponse:
        """Process a user question request using the Agentic RAG pipeline.

        Args:
            request: The incoming `ChatRequest` containing question, session_id,
                     selected_document_ids, enable_web_search, user_id, and request_id.

        Returns:
            A populated `ChatResponse`.
        """
        logger.info("Handling chat question for session: %s", request.session_id)
        return self._agentic_rag_service.process_chat(
            question=request.question,
            session_id=request.session_id,
            selected_document_ids=request.selected_document_ids,
            enable_web_search=request.enable_web_search,
            user_id=request.user_id,
            request_id=request.request_id,
        )
