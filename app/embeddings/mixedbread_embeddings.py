"""
Embedding generation.

Wraps the winning embedding model identified in the notebook
(`mixedbread-ai/mxbai-embed-large-v1`, cell 71) behind a small class so
the rest of the app depends on an interface, not a specific
HuggingFace model. `device` is env-configurable (see
`app.core.config`) rather than hardcoded to `"cuda"`, since most
deployment targets have no GPU -- this is the one intentional
deviation from the notebook's literal code, made necessary by moving
out of a GPU-backed Colab runtime.
"""

import logging

from langchain_huggingface import HuggingFaceEmbeddings

from app.utils.exceptions import EmbeddingGenerationError

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generates dense vector embeddings for documents and queries."""

    def __init__(self, model_name: str, device: str, normalize: bool) -> None:
        """
        Args:
            model_name: HuggingFace model identifier
                (default: `mixedbread-ai/mxbai-embed-large-v1`).
            device: `"cpu"` or `"cuda"`.
            normalize: Whether to L2-normalize embeddings.
        """
        logger.info("Loading embedding model '%s' on device '%s'", model_name, device)
        try:
            self._model = HuggingFaceEmbeddings(
                model_name=model_name,
                model_kwargs={"device": device},
                encode_kwargs={"normalize_embeddings": normalize},
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to load embedding model '%s'", model_name)
            raise EmbeddingGenerationError(
                f"Could not load embedding model: {model_name}"
            ) from exc

    @property
    def langchain_embeddings(self) -> HuggingFaceEmbeddings:
        """Expose the underlying LangChain embeddings object.

        Needed because `Chroma` (vectorstore) takes an `embedding_function`
        object directly rather than raw vectors.
        """
        return self._model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts (notebook cell 72).

        Raises:
            EmbeddingGenerationError: If the underlying model call fails.
        """
        try:
            embeddings = self._model.embed_documents(texts)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Embedding generation failed for %d texts", len(texts))
            raise EmbeddingGenerationError("Failed to generate document embeddings") from exc

        logger.info("Generated %d embeddings", len(embeddings))
        return embeddings

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query string.

        Raises:
            EmbeddingGenerationError: If the underlying model call fails.
        """
        try:
            return self._model.embed_query(text)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Query embedding failed")
            raise EmbeddingGenerationError("Failed to generate query embedding") from exc
