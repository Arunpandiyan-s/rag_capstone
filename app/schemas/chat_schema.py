"""
Pydantic request/response models for POST /chat.

Defines schemas for chat requests, sources (document and web),
retrieval metadata, and routing decisions. Designed to support stateless
document selection, web search toggling, 3-way routing decisions,
and rich source attribution.
"""

from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.core.constants import DEFAULT_SESSION_ID


class ChatRequest(BaseModel):
    """Request body for POST /chat."""

    question: str = Field(..., min_length=1, description="The user's question.")
    session_id: str = Field(
        default=DEFAULT_SESSION_ID,
        description="Identifies the chat session for history logging.",
    )
    user_id: str = Field(
        default="default_user",
        description="Identifies the user for analytics and access control.",
    )
    request_id: Optional[str] = Field(
        default=None,
        description="Unique request tracing identifier. Generated if not provided.",
    )
    selected_document_ids: list[str] = Field(
        default_factory=list,
        description="List of document IDs selected for retrieval filter.",
    )
    enable_web_search: bool = Field(
        default=True,
        description="Whether Tavily web search fallback is enabled by the user.",
    )


class SourceChunk(BaseModel):
    """A single retrieved document chunk cited as a source."""

    chunk_id: Optional[str] = None
    document_id: Optional[str] = None
    file_name: Optional[str] = None
    page_number: Optional[int] = None
    content_preview: str
    score: Optional[float] = Field(default=None, description="Similarity score of the chunk.")


class WebSource(BaseModel):
    """A web search result cited as a source."""

    title: str
    url: str
    snippet: str
    score: Optional[float] = Field(default=None, description="Relevance score from search provider.")


class RetrievalMetadata(BaseModel):
    """Diagnostic and performance metadata about document retrieval."""

    retrieved_chunks: int = Field(default=0, description="Total chunks retrieved.")
    selected_documents: int = Field(default=0, description="Count of active selected documents.")
    average_similarity: float = Field(
        default=0.0, description="Average similarity score across retrieved chunks."
    )


class LLMUsageInfo(BaseModel):
    """LLM invocation usage and cost analytics details."""

    model: str
    stage: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float
    latency_ms: float


class ChatResponse(BaseModel):
    """Response body for POST /chat."""

    answer: str
    session_id: str
    routing_decision: Literal["DOCUMENT_ONLY", "HYBRID", "WEB_ONLY"] = Field(
        default="DOCUMENT_ONLY",
        description="The intelligent 3-way routing decision made by the agent.",
    )
    document_sources: list[SourceChunk] = Field(
        default_factory=list, description="Document chunks used in response."
    )
    web_sources: list[WebSource] = Field(
        default_factory=list, description="Web search results used in response."
    )
    retrieval_metadata: Optional[RetrievalMetadata] = Field(
        default=None, description="Detailed retrieval stats."
    )
    usage: Optional[LLMUsageInfo] = Field(
        default=None, description="LLM usage and cost analytics for this request."
    )
    usages: list[LLMUsageInfo] = Field(
        default_factory=list, description="List of all LLM usages captured across stages."
    )
    sources: list[SourceChunk] = Field(
        default_factory=list,
        description="Backwards-compatible source list matching previous API schema.",
    )
