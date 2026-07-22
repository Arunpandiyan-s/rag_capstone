"""
Upload service.

Orchestrates the full ingestion pipeline that the notebook ran as a
linear sequence of cells: load PDF -> clean text -> chunk -> embed &
store. The notebook hardcoded `DOCUMENT_ID = "paper_001"` and a
literal `PAPER_TITLE` (cell 11); here both are derived per-upload
(UUID + optional user-supplied title, falling back to the file name)
since a real `/upload` endpoint must support arbitrary, repeated
uploads.
"""

import logging
import os
import uuid

from app.chunking.fixed_chunker import FixedChunker
from app.core.config import Settings
from app.core.constants import DEFAULT_PAPER_TITLE
from app.loaders.pdf_loader import PDFLoader
from app.models.document import DocumentIdentity
from app.preprocess.text_cleaner import TextCleaner
from app.schemas.upload_schema import UploadResponse
from app.services.vector_store_service import VectorStoreService
from app.utils.exceptions import FileTooLargeError, UnsupportedFileTypeError

logger = logging.getLogger(__name__)


class UploadService:
    """Handles validation, ingestion, and vector-store persistence of PDFs."""

    def __init__(
        self,
        settings: Settings,
        vector_store_service: VectorStoreService,
        pdf_loader: PDFLoader,
        text_cleaner: TextCleaner,
        chunker: FixedChunker,
    ) -> None:
        self._settings = settings
        self._vector_store_service = vector_store_service
        self._pdf_loader = pdf_loader
        self._text_cleaner = text_cleaner
        self._chunker = chunker

    def _validate(self, file_name: str, file_size_bytes: int) -> None:
        ext = os.path.splitext(file_name)[1].lower()
        if ext not in self._settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise UnsupportedFileTypeError(
                f"Unsupported file type '{ext}'. "
                f"Allowed: {self._settings.ALLOWED_UPLOAD_EXTENSIONS}"
            )

        max_bytes = self._settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if file_size_bytes > max_bytes:
            raise FileTooLargeError(
                f"File exceeds the {self._settings.MAX_UPLOAD_SIZE_MB}MB upload limit"
            )

    def ingest(
        self, file_bytes: bytes, original_file_name: str, paper_title: str | None = None
    ) -> UploadResponse:
        """Validate, save, and ingest an uploaded PDF end-to-end.

        Args:
            file_bytes: Raw uploaded file content.
            original_file_name: Client-provided file name (used for
                extension validation and metadata).
            paper_title: Optional human-readable title; defaults to the
                file name if not provided.

        Returns:
            An `UploadResponse` summarizing the ingestion result.
        """
        self._validate(original_file_name, len(file_bytes))

        document_id = uuid.uuid4().hex[:12]
        saved_path = os.path.join(self._settings.UPLOAD_DIR, f"{document_id}_{original_file_name}")
        os.makedirs(self._settings.UPLOAD_DIR, exist_ok=True)
        with open(saved_path, "wb") as f:
            f.write(file_bytes)

        identity = DocumentIdentity(
            document_id=document_id,
            paper_title=paper_title or original_file_name or DEFAULT_PAPER_TITLE,
            pdf_path=saved_path,
        )

        logger.info("Ingesting document_id=%s file=%s", identity.document_id, original_file_name)

        raw_documents = self._pdf_loader.load(identity.pdf_path)
        clean_documents = self._text_cleaner.clean_documents(
            raw_documents=raw_documents,
            document_id=identity.document_id,
            paper_title=identity.paper_title,
            pdf_path=identity.pdf_path,
        )
        chunks = self._chunker.split(clean_documents, id_prefix=identity.document_id)

        # Re-ingestion guard: clear any existing chunks for this document_id
        # before writing new ones. Not present in the notebook (which never
        # re-ingests) -- added because /upload must be safely repeatable.
        self._vector_store_service.store.delete_by_document_id(identity.document_id)
        self._vector_store_service.store.add_documents(chunks)

        return UploadResponse(
            document_id=identity.document_id,
            file_name=original_file_name,
            paper_title=identity.paper_title,
            num_pages=len(raw_documents),
            num_chunks=len(chunks),
            status="success",
        )
