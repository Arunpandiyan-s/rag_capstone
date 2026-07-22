"""
Text cleaning and metadata generation.

Preserves the exact cleaning logic from notebook cell 10, and the
metadata-tagging logic from cells 11-12, unchanged.
"""

import logging
import os
import re

from langchain_core.documents import Document

from app.core.constants import (
    META_DOCUMENT_ID,
    META_FILE_NAME,
    META_PAGE_NUMBER,
    META_PAPER_TITLE,
    META_SOURCE,
)
from app.utils.exceptions import EmptyDocumentError

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    """Normalize whitespace and strip null characters from raw PDF text.

    Logic is unchanged from the notebook's `clean_text()` (cell 10).

    Args:
        text: Raw page text as extracted by the PDF loader.

    Returns:
        Cleaned text: null bytes removed, repeated tabs/spaces collapsed,
        3+ newlines collapsed to 2, and lines/whole string stripped.
    """
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = "\n".join(line.strip() for line in text.splitlines())
    text = text.strip()
    return text


class TextCleaner:
    """Cleans raw page documents and attaches document-level metadata."""

    def clean_documents(
        self,
        raw_documents: list[Document],
        document_id: str,
        paper_title: str,
        pdf_path: str,
    ) -> list[Document]:
        """Clean raw pages and tag each with metadata (notebook cells 11-12).

        Empty pages (after cleaning) are dropped, matching the notebook's
        `if not cleaned_text: continue` behavior.

        Args:
            raw_documents: Per-page documents from `PDFLoader.load()`.
            document_id: Stable identifier assigned to this document.
            paper_title: Human-readable title for this document.
            pdf_path: Original path, used to derive the file name and as
                a metadata fallback for `source`.

        Returns:
            Cleaned `Document`s with `document_id`, `paper_title`,
            `file_name`, `source`, and `page_number` metadata.

        Raises:
            EmptyDocumentError: If every page is empty after cleaning.
        """
        file_name = os.path.basename(pdf_path)
        clean_documents: list[Document] = []

        for document in raw_documents:
            raw_text = document.page_content
            cleaned_text = clean_text(raw_text)

            if not cleaned_text:
                continue

            metadata = {
                META_DOCUMENT_ID: document_id,
                META_PAPER_TITLE: paper_title,
                META_FILE_NAME: file_name,
                META_SOURCE: document.metadata.get(META_SOURCE, pdf_path),
                META_PAGE_NUMBER: document.metadata.get("page", 0) + 1,
            }

            clean_documents.append(Document(page_content=cleaned_text, metadata=metadata))

        if not clean_documents:
            logger.error("All pages were empty after cleaning: %s", pdf_path)
            raise EmptyDocumentError(f"No usable text found in document: {pdf_path}")

        logger.info(
            "Cleaned %d/%d pages for document_id=%s",
            len(clean_documents),
            len(raw_documents),
            document_id,
        )
        return clean_documents
