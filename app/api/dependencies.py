"""
Dependency injection providers.

Every service is constructed once and cached (`lru_cache`) so
expensive resources -- the embedding model, the Chroma client, the
Gemini client -- are created a single time per process and reused
across requests. FastAPI route handlers depend on these via `Depends`.
"""

from functools import lru_cache

from app.chunking.fixed_chunker import FixedChunker
from app.core.config import Settings, get_settings
from app.loaders.pdf_loader import PDFLoader
from app.preprocess.text_cleaner import TextCleaner
from app.prompts.rag_prompt import build_rag_prompt
from app.services.agent_service import AgenticRagService
from app.services.chat_service import ChatService
from app.services.context_service import ContextService
from app.services.document_service import DocumentService
from app.services.embedding_service import EmbeddingService
from app.services.history_service import ChatHistoryStore
from app.services.llm_service import LLMService
from app.services.rag_service import RagService
from app.services.retrieval_service import FilteredRetrievalService, build_retriever_service
from app.services.routing_service import RoutingService
from app.services.upload_service import UploadService
from app.services.usage_tracker import UsageTracker
from app.services.vector_store_service import VectorStoreService
from app.services.web_search_service import WebSearchService, build_web_search_service


@lru_cache
def get_embedding_service() -> EmbeddingService:
    settings = get_settings()
    return EmbeddingService(settings)


@lru_cache
def get_vector_store_service() -> VectorStoreService:
    settings = get_settings()
    return VectorStoreService(settings, get_embedding_service())


@lru_cache
def get_usage_tracker() -> UsageTracker:
    settings = get_settings()
    return UsageTracker(settings)


@lru_cache
def get_llm_service() -> LLMService:
    settings = get_settings()
    return LLMService(settings, usage_tracker=get_usage_tracker())


@lru_cache
def get_history_store() -> ChatHistoryStore:
    return ChatHistoryStore()


@lru_cache
def get_pdf_loader() -> PDFLoader:
    return PDFLoader()


@lru_cache
def get_text_cleaner() -> TextCleaner:
    return TextCleaner()


@lru_cache
def get_fixed_chunker() -> FixedChunker:
    settings = get_settings()
    return FixedChunker(chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP)


@lru_cache
def get_upload_service() -> UploadService:
    settings = get_settings()
    return UploadService(
        settings=settings,
        vector_store_service=get_vector_store_service(),
        pdf_loader=get_pdf_loader(),
        text_cleaner=get_text_cleaner(),
        chunker=get_fixed_chunker(),
    )


@lru_cache
def get_document_service() -> DocumentService:
    return DocumentService(vector_store_service=get_vector_store_service())


@lru_cache
def get_filtered_retrieval_service() -> FilteredRetrievalService:
    settings = get_settings()
    return build_retriever_service(settings, get_vector_store_service())


@lru_cache
def get_web_search_service() -> WebSearchService:
    settings = get_settings()
    return build_web_search_service(settings)


@lru_cache
def get_routing_service() -> RoutingService:
    return RoutingService(llm_service=get_llm_service())


@lru_cache
def get_context_service() -> ContextService:
    return ContextService()


@lru_cache
def get_agentic_rag_service() -> AgenticRagService:
    return AgenticRagService(
        retrieval_service=get_filtered_retrieval_service(),
        routing_service=get_routing_service(),
        web_search_service=get_web_search_service(),
        context_service=get_context_service(),
        llm_service=get_llm_service(),
        history_store=get_history_store(),
    )


@lru_cache
def get_chat_service() -> ChatService:
    return ChatService(agentic_rag_service=get_agentic_rag_service())


@lru_cache
def get_rag_service() -> RagService:
    settings = get_settings()
    retriever_service = build_retriever_service(settings, get_vector_store_service())
    return RagService(
        retriever=get_vector_store_service().store.as_retriever(k=settings.TOP_K),
        prompt=build_rag_prompt(),
        llm_service=get_llm_service(),
        history_store=get_history_store(),
    )


def get_app_settings() -> Settings:
    """FastAPI-facing alias for `get_settings`, kept separate so tests can
    override just the API-facing dependency without touching the
    lower-level `core.config.get_settings` cache."""
    return get_settings()
