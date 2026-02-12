"""Embedding service supporting local and OpenAI models."""

from typing import Optional
import numpy as np
from openai import OpenAI

from app.config import settings


class EmbeddingService:
    """Service for generating embeddings."""

    def __init__(self):
        self.provider = settings.EMBEDDING_PROVIDER
        self.model_name = settings.EMBEDDING_MODEL
        self.batch_size = settings.EMBEDDING_BATCH_SIZE

        self._local_model = None
        self._openai_client = None

    @property
    def local_model(self):
        """Lazy load local model."""
        if self._local_model is None and self.provider == "local":
            from sentence_transformers import SentenceTransformer
            self._local_model = SentenceTransformer(self.model_name)
        return self._local_model

    @property
    def openai_client(self):
        """Lazy load OpenAI client."""
        if self._openai_client is None and self.provider == "openai":
            self._openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        return self._openai_client

    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings."""
        if self.provider == "local":
            return self.local_model.get_sentence_embedding_dimension()
        else:
            # OpenAI embedding dimensions
            model_dims = {
                "text-embedding-3-small": 1536,
                "text-embedding-3-large": 3072,
                "text-embedding-ada-002": 1536,
            }
            return model_dims.get(settings.OPENAI_EMBEDDING_MODEL, 1536)

    def embed_text(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        if self.provider == "local":
            embedding = self.local_model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        else:
            response = self.openai_client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=text,
            )
            return response.data[0].embedding

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts in batches."""
        embeddings = []

        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            batch_embeddings = self._embed_batch(batch)
            embeddings.extend(batch_embeddings)

        return embeddings

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts."""
        if self.provider == "local":
            embeddings = self.local_model.encode(texts, convert_to_numpy=True)
            return embeddings.tolist()
        else:
            response = self.openai_client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=texts,
            )
            return [item.embedding for item in response.data]

    def compute_similarity(
        self,
        embedding1: list[float],
        embedding2: list[float],
    ) -> float:
        """Compute cosine similarity between two embeddings."""
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        return float(np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2)))

    def find_similar(
        self,
        query_embedding: list[float],
        candidate_embeddings: list[list[float]],
        top_k: int = 10,
    ) -> list[tuple[int, float]]:
        """Find top-k similar embeddings."""
        query_vec = np.array(query_embedding)
        candidate_vecs = np.array(candidate_embeddings)

        # Compute cosine similarities
        query_norm = np.linalg.norm(query_vec)
        candidate_norms = np.linalg.norm(candidate_vecs, axis=1)

        similarities = np.dot(candidate_vecs, query_vec) / (candidate_norms * query_norm)

        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]

        return [(int(idx), float(similarities[idx])) for idx in top_indices]
