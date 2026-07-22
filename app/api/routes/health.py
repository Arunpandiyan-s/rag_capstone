"""GET /health -- liveness and vector store connectivity check."""

import logging

from fastapi import APIRouter, Depends

from app.api.dependencies import get_app_settings, get_vector_store_service
from app.core.config import Settings
from app.schemas.health_schema import HealthResponse
from app.services.vector_store_service import VectorStoreService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    settings: Settings = Depends(get_app_settings),
    vector_store_service: VectorStoreService = Depends(get_vector_store_service),
) -> HealthResponse:
    """Report application liveness and vector store connectivity."""
    try:
        document_count = vector_store_service.store.count()
        reachable = True
    except Exception:  # noqa: BLE001
        logger.exception("Health check: vector store unreachable")
        document_count = 0
        reachable = False

    return HealthResponse(
        status="ok" if reachable else "degraded",
        app_name=settings.APP_NAME,
        vector_store_reachable=reachable,
        collection_document_count=document_count,
    )
