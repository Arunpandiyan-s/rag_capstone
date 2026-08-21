"""
Application entrypoint.

Creates the FastAPI app, wires up logging, CORS, routers, and a
central exception-to-HTTP mapping for every custom exception type
defined in `app.utils.exceptions`.
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import chat, documents, health, history, upload
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import create_tables_if_not_exists
from app.services.web_search_service import WebSearchError
from app.utils.exceptions import (
    EmbeddingGenerationError,
    EmptyDocumentError,
    FileTooLargeError,
    LLMGenerationError,
    LLMTimeoutError,
    PDFCorruptedError,
    PDFNotFoundError,
    RagBackendError,
    RetrievalError,
    UnsupportedFileTypeError,
    VectorStoreError,
)

logger = logging.getLogger(__name__)

# Fallback status codes for exception types not already handled inline
# by a specific route (defense in depth -- routes map the exceptions
# they can raise explicitly; this catches anything that slips through).
_EXCEPTION_STATUS_MAP: dict[type[RagBackendError], int] = {
    PDFNotFoundError: status.HTTP_404_NOT_FOUND,
    PDFCorruptedError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    EmptyDocumentError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    UnsupportedFileTypeError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    FileTooLargeError: status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
    EmbeddingGenerationError: status.HTTP_502_BAD_GATEWAY,
    VectorStoreError: status.HTTP_502_BAD_GATEWAY,
    RetrievalError: status.HTTP_502_BAD_GATEWAY,
    WebSearchError: status.HTTP_502_BAD_GATEWAY,
    LLMTimeoutError: status.HTTP_504_GATEWAY_TIMEOUT,
    LLMGenerationError: status.HTTP_502_BAD_GATEWAY,
}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RagBackendError)
    async def handle_rag_backend_error(request: Request, exc: RagBackendError) -> JSONResponse:
        status_code = _EXCEPTION_STATUS_MAP.get(type(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)
        logger.error("Unhandled %s on %s: %s", type(exc).__name__, request.url.path, exc)
        return JSONResponse(status_code=status_code, content={"detail": str(exc)})


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings)
    settings.ensure_directories()
    create_tables_if_not_exists()

    app = FastAPI(
        title=settings.APP_NAME,
        description="Production backend for a document-grounded RAG assistant.",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.CORS_ALLOW_ORIGINS),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(upload.router)
    app.include_router(documents.router)
    app.include_router(chat.router)
    app.include_router(history.router)

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "status": "healthy",
            "message": f"Welcome to {settings.APP_NAME}",
            "docs": "/docs",
            "health": "/health",
        }

    logger.info("%s initialized (env=%s)", settings.APP_NAME, settings.APP_ENV)
    return app
    


app = create_app()
