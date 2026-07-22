"""Service-layer wrapper around `ChromaVectorStore`."""

from app.core.config import Settings
from app.services.embedding_service import EmbeddingService
from app.vectorstore.chroma_store import ChromaVectorStore


class VectorStoreService:
    """Owns the Chroma-backed vector store for the app lifetime."""

    def __init__(self, settings: Settings, embedding_service: EmbeddingService) -> None:
        self._store = ChromaVectorStore(
            embedding_function=embedding_service.generator.langchain_embeddings,
            persist_directory=settings.CHROMA_PATH,
            collection_name=settings.COLLECTION_NAME,
        )

    @property
    def store(self) -> ChromaVectorStore:
        return self._store
