"""Pydantic response model for GET /health."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response body for GET /health."""

    status: str
    app_name: str
    vector_store_reachable: bool
    collection_document_count: int
