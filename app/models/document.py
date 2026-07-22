"""
Internal document identity model.

Not a Pydantic API schema (see `app.schemas` for those) -- this is a
small internal dataclass used to carry document identity through the
ingestion pipeline (loader -> cleaner -> chunker -> vector store).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentIdentity:
    """Identifies a single uploaded source document.

    Attributes:
        document_id: Stable unique identifier (notebook: `DOCUMENT_ID`).
        paper_title: Human-readable title (notebook: `PAPER_TITLE`).
        pdf_path: Filesystem path to the stored PDF.
    """

    document_id: str
    paper_title: str
    pdf_path: str
