"""POST /upload -- ingest a PDF into the vector store."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.dependencies import get_upload_service
from app.schemas.upload_schema import UploadResponse
from app.services.upload_service import UploadService
from app.utils.exceptions import (
    EmptyDocumentError,
    FileTooLargeError,
    PDFCorruptedError,
    PDFNotFoundError,
    UnsupportedFileTypeError,
    VectorStoreError,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    paper_title: Optional[str] = None,
    upload_service: UploadService = Depends(get_upload_service),
) -> UploadResponse:
    """Upload and ingest a PDF: load, clean, chunk, embed, and store it."""
    file_bytes = await file.read()

    try:
        return upload_service.ingest(
            file_bytes=file_bytes,
            original_file_name=file.filename or "uploaded.pdf",
            paper_title=paper_title,
        )
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc))
    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)
        )
    except PDFNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except PDFCorruptedError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except EmptyDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except VectorStoreError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
