"""
Fixed-size chunking.

The notebook compared fixed / recursive / semantic chunking (cells
17-41) and Hit@k / MRR evaluation (cells 63-70) confirmed fixed
chunking as the strategy actually used downstream (cell 82 persists
`fixed_chunks` to Chroma). This module carries that winning strategy
into production, unchanged (`CharacterTextSplitter`, notebook cell 19).
"""

import logging

from langchain_core.documents import Document
from langchain_text_splitters import CharacterTextSplitter

from app.core.constants import CHUNKING_STRATEGY_FIXED, META_CHUNK_ID, META_CHUNKING_STRATEGY

logger = logging.getLogger(__name__)


class FixedChunker:
    """Splits cleaned documents into fixed-size, overlapping chunks."""

    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        """
        Args:
            chunk_size: Target chunk length in characters.
            chunk_overlap: Overlap between consecutive chunks, in characters.
        """
        self._splitter = CharacterTextSplitter(
            separator="",
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
        )

    def split(self, documents: list[Document], id_prefix: str) -> list[Document]:
        """Split documents into chunks and tag each with a stable chunk_id.

        Args:
            documents: Cleaned, per-page `Document`s.
            id_prefix: Prefix used to build each chunk's `chunk_id`
                (e.g. the source `document_id`), so chunk IDs stay
                unique and traceable across separately-uploaded documents.

        Returns:
            Chunked `Document`s with `chunk_id` and `chunking_strategy`
            metadata attached (notebook cell 22).
        """
        chunks = self._splitter.split_documents(documents)

        for i, chunk in enumerate(chunks):
            chunk.metadata[META_CHUNK_ID] = f"{id_prefix}_fixed_chunk_{i}"
            chunk.metadata[META_CHUNKING_STRATEGY] = CHUNKING_STRATEGY_FIXED

        logger.info("Split %d documents into %d fixed chunks", len(documents), len(chunks))
        return chunks
