"""
PDF loading.

Wraps `langchain_community.document_loaders.PyPDFLoader` (notebook
cells 3-4) with existence/corruption checks and logging in place of
`print()`.
"""

import logging
import os

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

from app.utils.exceptions import EmptyDocumentError, PDFCorruptedError, PDFNotFoundError

logger = logging.getLogger(__name__)


class PDFLoader:
    """Loads a PDF file from disk into a list of per-page `Document`s."""

    def load(self, pdf_path: str) -> list[Document]:
        """Load a PDF into raw, per-page LangChain `Document` objects.

        Args:
            pdf_path: Absolute or relative path to the PDF file.

        Returns:
            One `Document` per page, with unmodified page content and
            loader-provided metadata (matches notebook cell 4 exactly).

        Raises:
            PDFNotFoundError: If `pdf_path` does not exist.
            PDFCorruptedError: If the file exists but cannot be parsed.
            EmptyDocumentError: If parsing succeeds but yields zero pages.
        """
        if not os.path.exists(pdf_path):
            logger.error("PDF not found: %s", pdf_path)
            raise PDFNotFoundError(f"PDF file does not exist: {pdf_path}")

        logger.info("Loading PDF: %s", pdf_path)
        try:
            loader = PyPDFLoader(pdf_path)
            raw_documents = loader.load()
        except Exception as exc:  # noqa: BLE001 - convert any parser failure
            logger.exception("Failed to parse PDF: %s", pdf_path)
            raise PDFCorruptedError(f"Could not parse PDF file: {pdf_path}") from exc

        if not raw_documents:
            logger.error("PDF parsed but contains no pages: %s", pdf_path)
            raise EmptyDocumentError(f"PDF contains no readable pages: {pdf_path}")

        logger.info("PDF loaded successfully: %s (%d pages)", pdf_path, len(raw_documents))
        return raw_documents
