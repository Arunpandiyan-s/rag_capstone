"""
Custom exception hierarchy.

Every failure mode called out in the project brief (missing/corrupted
PDF, empty documents, embedding failures, Chroma failures, Gemini
failures, timeouts) gets its own exception type here, so route
handlers can map each one to the correct HTTP status code instead of
leaking raw tracebacks (see `app.main.register_exception_handlers`).
"""


class RagBackendError(Exception):
    """Base class for all application-specific errors."""


# --- Upload / document loading -------------------------------------------


class PDFNotFoundError(RagBackendError):
    """Raised when the referenced PDF file does not exist on disk."""


class PDFCorruptedError(RagBackendError):
    """Raised when a PDF exists but cannot be parsed."""


class EmptyDocumentError(RagBackendError):
    """Raised when a PDF produces zero usable (non-empty) pages/chunks."""


class UnsupportedFileTypeError(RagBackendError):
    """Raised when an uploaded file's extension is not allowed."""


class FileTooLargeError(RagBackendError):
    """Raised when an uploaded file exceeds the configured size limit."""


# --- Embeddings -------------------------------------------------------------


class EmbeddingGenerationError(RagBackendError):
    """Raised when the embedding model fails to embed text."""


# --- Vector store -------------------------------------------------------------


class VectorStoreError(RagBackendError):
    """Raised when ChromaDB add/query/delete operations fail."""


# --- LLM ------------------------------------------------------------------------


class LLMGenerationError(RagBackendError):
    """Raised when the Gemini LLM fails to produce a response."""


class LLMTimeoutError(RagBackendError):
    """Raised when a call to the LLM exceeds the configured timeout."""


# --- Retrieval / chat -------------------------------------------------------------


class RetrievalError(RagBackendError):
    """Raised when the retriever fails to fetch context chunks."""


class SessionNotFoundError(RagBackendError):
    """Raised when a chat session referenced by the client doesn't exist."""
