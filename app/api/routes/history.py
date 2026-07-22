"""GET /history and POST /clear -- chat history log management."""

import logging

from fastapi import APIRouter, Depends

from app.api.dependencies import get_history_store
from app.core.constants import DEFAULT_SESSION_ID
from app.schemas.history_schema import ClearRequest, HistoryResponse
from app.services.history_service import ChatHistoryStore

logger = logging.getLogger(__name__)

router = APIRouter(tags=["history"])


@router.get("/history", response_model=HistoryResponse)
def get_history(
    session_id: str = DEFAULT_SESSION_ID,
    history_store: ChatHistoryStore = Depends(get_history_store),
) -> HistoryResponse:
    """Return the logged question/answer pairs for a session."""
    messages = history_store.get_history(session_id)
    return HistoryResponse(session_id=session_id, messages=messages)


@router.post("/clear", status_code=204)
def clear_history(
    request: ClearRequest,
    history_store: ChatHistoryStore = Depends(get_history_store),
) -> None:
    """Clear the chat history log for a session."""
    history_store.clear(request.session_id)
