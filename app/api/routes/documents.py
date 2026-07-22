"""
API routes for document management: GET /documents and DELETE /documents/{document_id}.
"""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_document_service
from app.services.document_service import DocumentService
from app.utils.exceptions import VectorStoreError

logger = logging.getLogger(__name__)

router = APIRouter(tags=["documents"])


@router.get("/documents", response_model=list[dict[str, Any]])
def list_documents(
    document_service: DocumentService = Depends(get_document_service),
) -> list[dict[str, Any]]:
    """Retrieve all uploaded documents stored in the vector database."""
    try:
        return document_service.get_all_documents()
    except VectorStoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        )


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    document_service: DocumentService = Depends(get_document_service),
) -> None:
    """Delete a document and all associated chunks by document_id."""
    try:
        document_service.delete_document(document_id)
    except VectorStoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        )
