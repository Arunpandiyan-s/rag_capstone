"""
RAG service.

Composes retriever -> prompt -> LLM -> output parser into a LangChain
LCEL chain, exactly as notebook cells 95-96. Retriever, prompt, and
LLM are all injected constructor arguments (not built internally) so
Phase 5's LangGraph agent can later substitute its own
retrieval/decision logic without modifying this class.
"""

import logging

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.retrievers import BaseRetriever

from app.schemas.chat_schema import ChatResponse, SourceChunk
from app.services.history_service import ChatHistoryStore
from app.services.llm_service import LLMService
from app.utils.exceptions import LLMGenerationError, RetrievalError

logger = logging.getLogger(__name__)

_SOURCE_PREVIEW_CHARS = 300


class RagService:
    """Answers questions by retrieving context and generating with the LLM."""

    def __init__(
        self,
        retriever: BaseRetriever,
        prompt: ChatPromptTemplate,
        llm_service: LLMService,
        history_store: ChatHistoryStore,
    ) -> None:
        self._retriever = retriever
        self._prompt = prompt
        self._llm_service = llm_service
        self._history_store = history_store

    def answer(self, question: str, session_id: str) -> ChatResponse:
        """Answer a question using retrieval-augmented generation.

        Args:
            question: The user's question.
            session_id: Session identifier for history logging.

        Returns:
            A `ChatResponse` with the generated answer and cited sources.

        Raises:
            RetrievalError: If fetching context chunks fails.
            LLMGenerationError: If the LLM fails to generate an answer.
        """
        try:
            source_docs = self._retriever.invoke(question)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Retrieval failed for question: %s", question)
            raise RetrievalError("Failed to retrieve context for the question") from exc

        try:
            formatted_chunks = [d.page_content for d in source_docs]
            context_str = "\n\n".join(formatted_chunks)
            formatted_prompt = self._prompt.format_messages(context=context_str, question=question)

            result = self._llm_service.invoke(
                prompt=formatted_prompt,
                stage="rag_answer",
                session_id=session_id,
            )
            answer_text = result.content
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM generation failed for question: %s", question)
            raise LLMGenerationError("Failed to generate an answer") from exc

        sources = [
            SourceChunk(
                chunk_id=doc.metadata.get("chunk_id"),
                document_id=doc.metadata.get("document_id"),
                page_number=doc.metadata.get("page_number"),
                content_preview=doc.page_content[:_SOURCE_PREVIEW_CHARS],
            )
            for doc in source_docs
        ]

        self._history_store.add_message(session_id, question, answer_text)

        return ChatResponse(answer=answer_text, session_id=session_id, sources=sources)
