"""
ChromaDB vector store.

Wraps `langchain_community.vectorstores.Chroma` (notebook cells 79-84).
`collection_name` is a constructor parameter rather than hardcoded to
`"agentic_rag"`, so Phase 2 (per-user isolated document collections)
can pass a user-specific collection name later without touching this
class.
"""

import logging

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app.core.constants import META_DOCUMENT_ID
from app.utils.exceptions import VectorStoreError

logger = logging.getLogger(__name__)


class ChromaVectorStore:
    """Persists and queries document chunks in a Chroma collection."""

    def __init__(
        self,
        embedding_function: Embeddings,
        persist_directory: str,
        collection_name: str,
    ) -> None:
        """
        Args:
            embedding_function: A LangChain `Embeddings` instance
                (e.g. `EmbeddingGenerator.langchain_embeddings`).
            persist_directory: Filesystem path for Chroma's on-disk store.
            collection_name: Chroma collection to read/write. Defaults to
                the configured `COLLECTION_NAME`, but callers may pass a
                different value (e.g. a per-user collection) later.
        """
        try:
            self._store = Chroma(
                collection_name=collection_name,
                embedding_function=embedding_function,
                persist_directory=persist_directory,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to initialize Chroma collection '%s'", collection_name)
            raise VectorStoreError(
                f"Could not initialize vector store collection: {collection_name}"
            ) from exc

        self.collection_name = collection_name

    def add_documents(self, documents: list[Document]) -> int:
        """Add chunked documents to the collection.

        Strips any `embedding` metadata key first -- Chroma's metadata
        store only accepts scalar values, and the notebook itself drops
        this key before calling `add_documents` (cell 82).

        Args:
            documents: Chunked `Document`s to persist.

        Returns:
            Number of documents added.

        Raises:
            VectorStoreError: If the underlying Chroma call fails.
        """
        for doc in documents:
            doc.metadata.pop("embedding", None)

        try:
            self._store.add_documents(documents)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to add %d documents to Chroma", len(documents))
            raise VectorStoreError("Failed to store documents in vector database") from exc

        logger.info("Stored %d chunks in collection '%s'", len(documents), self.collection_name)
        return len(documents)

    def delete_by_document_id(self, document_id: str) -> None:
        """Delete all chunks belonging to a given `document_id`.

        Used by `UploadService` as a re-ingestion guard: re-uploading the
        same document replaces its old chunks rather than duplicating
        them. Not present in the original notebook (which never
        re-ingests), added as a necessary safeguard for a repeatable
        `/upload` endpoint.

        Raises:
            VectorStoreError: If the underlying Chroma call fails.
        """
        try:
            self._store._collection.delete(where={META_DOCUMENT_ID: document_id})
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to delete existing chunks for document_id=%s", document_id)
            raise VectorStoreError(
                f"Failed to clear existing chunks for document_id={document_id}"
            ) from exc

    def similarity_search(self, query: str, k: int) -> list[Document]:
        """Run a similarity search against the collection (notebook cell 85).

        Raises:
            VectorStoreError: If the underlying Chroma call fails.
        """
        try:
            return self._store.similarity_search(query, k=k)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Similarity search failed for query: %s", query)
            raise VectorStoreError("Vector store similarity search failed") from exc

    def similarity_search_with_score(
        self, query: str, k: int, filter_dict: dict | None = None
    ) -> list[tuple[Document, float]]:
        """Run similarity search returning tuples of (Document, score) with metadata filter.

        Raises:
            VectorStoreError: If the underlying Chroma call fails.
        """
        try:
            return self._store.similarity_search_with_score(query, k=k, filter=filter_dict)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Filtered similarity search failed for query: %s", query)
            raise VectorStoreError("Vector store similarity search failed") from exc

    def as_retriever(self, k: int):
        """Return a LangChain retriever bound to this collection (cell 87)."""
        return self._store.as_retriever(search_kwargs={"k": k})

    def count(self) -> int:
        """Return the number of chunks currently stored (notebook cell 84)."""
        try:
            return self._store._collection.count()
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to count documents in collection")
            raise VectorStoreError("Failed to read vector store collection count") from exc
