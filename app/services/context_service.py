"""
Context Service.

Responsible for merging Document Context chunks and Web Search results into clearly
demarcated, structured text sections for grounded prompt generation.
"""

import logging
from typing import Sequence

from langchain_core.documents import Document

from app.schemas.chat_schema import WebSource

logger = logging.getLogger(__name__)


class ContextService:
    """Formats and merges document context and web search results."""

    def format_document_context(self, documents: Sequence[Document]) -> str:
        """Format a list of document chunks into a structured text string."""
        if not documents:
            return "No document context available."

        formatted_blocks = []
        for idx, doc in enumerate(documents, 1):
            file_name = doc.metadata.get("file_name", "Document")
            page_number = doc.metadata.get("page_number", "N/A")
            formatted_blocks.append(
                f"[Doc {idx}] Source: {file_name} (Page {page_number})\n{doc.page_content}"
            )

        return "\n\n".join(formatted_blocks)

    def format_web_context(self, web_sources: Sequence[WebSource]) -> str:
        """Format a list of web search sources into a structured text string."""
        if not web_sources:
            return "No web context available."

        formatted_blocks = []
        for idx, web in enumerate(web_sources, 1):
            formatted_blocks.append(
                f"[Web {idx}] Title: {web.title}\nURL: {web.url}\nSnippet: {web.snippet}"
            )

        return "\n\n".join(formatted_blocks)

    def build_hybrid_context(
        self,
        documents: Sequence[Document],
        web_sources: Sequence[WebSource],
    ) -> tuple[str, str]:
        """Format both Document Context and Web Context independently.

        Returns:
            Tuple of (formatted_document_context, formatted_web_context)
        """
        doc_str = self.format_document_context(documents)
        web_str = self.format_web_context(web_sources)
        return doc_str, web_str
