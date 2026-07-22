"""Pydantic request/response models for GET /history and POST /clear."""

from pydantic import BaseModel, Field

from app.core.constants import DEFAULT_SESSION_ID


class ChatMessage(BaseModel):
    """A single logged question/answer pair."""

    question: str
    answer: str
    timestamp: str


class HistoryResponse(BaseModel):
    """Response body for GET /history."""

    session_id: str
    messages: list[ChatMessage] = Field(default_factory=list)


class ClearRequest(BaseModel):
    """Request body for POST /clear."""

    session_id: str = Field(default=DEFAULT_SESSION_ID)
