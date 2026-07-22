"""Pydantic request/response models for POST /upload."""

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    """Response returned after a document is ingested successfully."""

    document_id: str = Field(..., description="Stable identifier assigned to the document.")
    file_name: str = Field(..., description="Original uploaded file name.")
    paper_title: str = Field(..., description="Title associated with the document.")
    num_pages: int = Field(..., description="Number of pages parsed from the PDF.")
    num_chunks: int = Field(..., description="Number of chunks stored in the vector store.")
    status: str = Field(default="success", description="Ingestion status.")
