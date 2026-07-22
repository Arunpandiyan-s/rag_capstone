"""
Retrieval.

Thin wrapper around `ChromaVectorStore.as_retriever()` (notebook cell
87). Kept as its own module/class (rather than inlined in the service
layer) so Phase 5's LangGraph agent can later swap in alternative
retrieval strategies behind the same interface.
"""

import logging

from langchain_core.retrievers import BaseRetriever

from app.utils.exceptions import RetrievalError
from app.vectorstore.chroma_store import ChromaVectorStore

logger = logging.getLogger(__name__)


class RetrieverService:
    """Produces a LangChain retriever bound to a vector store collection."""

    def __init__(self, vector_store: ChromaVectorStore, top_k: int) -> None:
        """
        Args:
            vector_store: The Chroma-backed store to retrieve from.
            top_k: Number of chunks to retrieve per query.
        """
        self._vector_store = vector_store
        self._top_k = top_k

    def get_retriever(self) -> BaseRetriever:
        """Return a configured LangChain retriever.

        Raises:
            RetrievalError: If the retriever cannot be constructed.
        """
        try:
            return self._vector_store.as_retriever(k=self._top_k)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to construct retriever")
            raise RetrievalError("Failed to initialize document retriever") from exc
