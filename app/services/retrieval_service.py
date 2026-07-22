"""
Retrieval Service.

Executes vector similarity search filtered statelessly by `selected_document_ids`.
Returns retrieved `Document` objects along with structured `SourceChunk` model instances
and `RetrievalMetadata` diagnostic metrics.
"""

import logging
from typing import Optional

from langchain_core.documents import Document

from app.core.config import Settings
from app.schemas.chat_schema import RetrievalMetadata, SourceChunk
from app.services.vector_store_service import VectorStoreService
from app.utils.exceptions import RetrievalError

logger = logging.getLogger(__name__)

_SOURCE_PREVIEW_CHARS = 300


class FilteredRetrievalService:
    """Retrieves chunks from vector store filtered statelessly by selected document IDs."""

    def __init__(self, vector_store_service: VectorStoreService, top_k: int = 3) -> None:
        self._vector_store = vector_store_service.store
        self._top_k = top_k

    def retrieve(
        self,
        query: str,
        selected_document_ids: Optional[list[str]] = None,
    ) -> tuple[list[Document], list[SourceChunk], RetrievalMetadata]:
        """Retrieve top-K chunks matching query, filtered by selected document IDs.

        Args:
            query: User's search query.
            selected_document_ids: Optional list of document IDs to restrict search to.

        Returns:
            Tuple of:
              - list of LangChain Document objects
              - list of SourceChunk model objects
              - RetrievalMetadata metrics
        """
        filter_dict: Optional[dict] = None

        if selected_document_ids:
            clean_ids = [doc_id.strip() for doc_id in selected_document_ids if doc_id.strip()]
            if len(clean_ids) == 1:
                filter_dict = {"document_id": clean_ids[0]}
            elif len(clean_ids) > 1:
                filter_dict = {"document_id": {"$in": clean_ids}}

        logger.info(
            "Executing retrieval for query: '%s' with filter: %s",
            query,
            filter_dict,
        )

        try:
            results_with_scores = self._vector_store.similarity_search_with_score(
                query=query,
                k=self._top_k,
                filter_dict=filter_dict,
            )
        except Exception as exc:
            logger.exception("Retrieval failed for query: '%s'", query)
            raise RetrievalError("Failed to retrieve context chunks from vector database") from exc

        documents: list[Document] = []
        source_chunks: list[SourceChunk] = []
        scores: list[float] = []

        for doc, score in results_with_scores:
            documents.append(doc)
            scores.append(float(score))

            source_chunks.append(
                SourceChunk(
                    chunk_id=doc.metadata.get("chunk_id"),
                    document_id=doc.metadata.get("document_id"),
                    file_name=doc.metadata.get("file_name"),
                    page_number=doc.metadata.get("page_number"),
                    content_preview=doc.page_content[:_SOURCE_PREVIEW_CHARS],
                    score=round(float(score), 4),
                )
            )

        avg_similarity = float(sum(scores) / len(scores)) if scores else 0.0

        metadata = RetrievalMetadata(
            retrieved_chunks=len(documents),
            selected_documents=len(selected_document_ids) if selected_document_ids else 0,
            average_similarity=round(avg_similarity, 4),
        )

        logger.info(
            "Retrieved %d chunks. Avg similarity score: %.4f",
            len(documents),
            avg_similarity,
        )

        return documents, source_chunks, metadata


def build_retriever_service(
    settings: Settings, vector_store_service: VectorStoreService
) -> FilteredRetrievalService:
    """Construct a `FilteredRetrievalService` bound to the shared vector store."""
    return FilteredRetrievalService(
        vector_store_service=vector_store_service,
        top_k=settings.TOP_K,
    )
