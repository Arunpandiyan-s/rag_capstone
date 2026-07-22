"""
Document Service.

Responsible for retrieving the list of uploaded documents and deleting them.
Interacts with the ChromaVectorStore to extract unique documents from metadata.
"""

import logging
from typing import Any

from chromadb.api.types import IncludeEnum

from app.services.vector_store_service import VectorStoreService
from app.utils.exceptions import VectorStoreError

logger = logging.getLogger(__name__)


class DocumentService:
    """Manages document-level operations (listing, deleting)."""

    def __init__(self, vector_store_service: VectorStoreService) -> None:
        self._vector_store_service = vector_store_service

    def get_all_documents(self) -> list[dict[str, Any]]:
        """Retrieve a list of all unique documents currently stored.
        
        Returns:
            A list of dictionaries containing document metadata.
        """
        try:
            # Fetch all metadata from Chroma
            # This is fine for a small-to-medium number of chunks, but in a 
            # highly scaled production app we would want a separate relational DB.
            collection = self._vector_store_service.store._store._collection
            result = collection.get(include=[IncludeEnum.metadatas])
            
            metadatas = result.get("metadatas") or []
            
            # Extract unique documents
            documents = {}
            for meta in metadatas:
                doc_id = meta.get("document_id")
                if not doc_id:
                    continue
                
                if doc_id not in documents:
                    documents[doc_id] = {
                        "document_id": doc_id,
                        "file_name": meta.get("file_name", "Unknown File"),
                        "paper_title": meta.get("paper_title", ""),
                        "num_pages": meta.get("num_pages", 0),
                    }
                    
            return list(documents.values())
        except Exception as exc:
            logger.exception("Failed to retrieve documents from vector store.")
            raise VectorStoreError("Failed to retrieve documents.") from exc

    def delete_document(self, document_id: str) -> None:
        """Delete a document by its document_id.
        
        Args:
            document_id: The ID of the document to delete.
        """
        # ChromaVectorStore already has a helper for this
        self._vector_store_service.store.delete_by_document_id(document_id)
        logger.info("Deleted document %s", document_id)
