"""Service-layer wrapper around `EmbeddingGenerator`."""

import logging

from app.core.config import Settings
from app.embeddings.mixedbread_embeddings import EmbeddingGenerator

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Owns the (expensive-to-load) embedding model for the app lifetime."""

    def __init__(self, settings: Settings) -> None:
        self._generator = EmbeddingGenerator(
            model_name=settings.EMBEDDING_MODEL,
            device=settings.EMBEDDING_DEVICE,
            normalize=settings.EMBEDDING_NORMALIZE,
        )

    @property
    def generator(self) -> EmbeddingGenerator:
        return self._generator
