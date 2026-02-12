"""Vector store service using in-memory numpy-based storage.

This is a simplified implementation for demo purposes.
For production, use ChromaDB, FAISS, or Pinecone.
"""

import json
import os
from typing import Optional
import numpy as np

from app.config import settings


class VectorStoreService:
    """Service for vector storage and retrieval using numpy."""

    def __init__(self):
        # Ensure persist directory exists
        os.makedirs(settings.VECTOR_STORE_PATH, exist_ok=True)
        self.store_path = os.path.join(settings.VECTOR_STORE_PATH, "vectors.json")

        # In-memory storage
        self._ids: list[str] = []
        self._embeddings: list[list[float]] = []
        self._metadatas: list[dict] = []
        self._documents: list[str] = []

        # Load from disk if exists
        self._load()

    def _load(self) -> None:
        """Load stored vectors from disk."""
        if os.path.exists(self.store_path):
            try:
                with open(self.store_path, "r") as f:
                    data = json.load(f)
                    self._ids = data.get("ids", [])
                    self._embeddings = data.get("embeddings", [])
                    self._metadatas = data.get("metadatas", [])
                    self._documents = data.get("documents", [])
            except Exception:
                pass

    def _save(self) -> None:
        """Save vectors to disk."""
        with open(self.store_path, "w") as f:
            json.dump({
                "ids": self._ids,
                "embeddings": self._embeddings,
                "metadatas": self._metadatas,
                "documents": self._documents,
            }, f)

    def add_embeddings(
        self,
        chunk_ids: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict],
        documents: Optional[list[str]] = None,
    ) -> None:
        """Add embeddings to the vector store."""
        for i, chunk_id in enumerate(chunk_ids):
            if chunk_id not in self._ids:
                self._ids.append(chunk_id)
                self._embeddings.append(embeddings[i])
                self._metadatas.append(metadatas[i])
                self._documents.append(documents[i] if documents else "")
        self._save()

    def add_embedding(
        self,
        chunk_id: str,
        embedding: list[float],
        metadata: dict,
        document: Optional[str] = None,
    ) -> None:
        """Add a single embedding to the vector store."""
        self.add_embeddings(
            chunk_ids=[chunk_id],
            embeddings=[embedding],
            metadatas=[metadata],
            documents=[document] if document else None,
        )

    def _cosine_similarity(
        self,
        query: np.ndarray,
        embeddings: np.ndarray,
    ) -> np.ndarray:
        """Compute cosine similarity between query and embeddings."""
        query_norm = np.linalg.norm(query)
        emb_norms = np.linalg.norm(embeddings, axis=1)
        # Avoid division by zero
        emb_norms = np.where(emb_norms == 0, 1, emb_norms)
        similarities = np.dot(embeddings, query) / (emb_norms * query_norm)
        return similarities

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        filter_dict: Optional[dict] = None,
    ) -> dict:
        """Search for similar embeddings."""
        if not self._embeddings:
            return {"ids": [], "distances": [], "metadatas": [], "documents": []}

        # Apply filters
        valid_indices = list(range(len(self._ids)))
        if filter_dict:
            valid_indices = self._apply_filters(filter_dict)

        if not valid_indices:
            return {"ids": [], "distances": [], "metadatas": [], "documents": []}

        # Get filtered embeddings
        filtered_embeddings = np.array([self._embeddings[i] for i in valid_indices])
        query = np.array(query_embedding)

        # Compute similarities
        similarities = self._cosine_similarity(query, filtered_embeddings)

        # Get top-k indices
        top_k = min(top_k, len(valid_indices))
        top_indices = np.argsort(similarities)[::-1][:top_k]

        # Build results
        result_ids = []
        result_distances = []
        result_metadatas = []
        result_documents = []

        for idx in top_indices:
            orig_idx = valid_indices[idx]
            result_ids.append(self._ids[orig_idx])
            # Convert similarity to distance (1 - similarity for cosine)
            result_distances.append(float(1 - similarities[idx]))
            result_metadatas.append(self._metadatas[orig_idx])
            result_documents.append(self._documents[orig_idx])

        return {
            "ids": result_ids,
            "distances": result_distances,
            "metadatas": result_metadatas,
            "documents": result_documents,
        }

    def _apply_filters(self, filter_dict: dict) -> list[int]:
        """Apply filters and return valid indices."""
        valid_indices = []

        for i, metadata in enumerate(self._metadatas):
            if self._matches_filter(metadata, filter_dict):
                valid_indices.append(i)

        return valid_indices

    def _matches_filter(self, metadata: dict, filter_dict: dict) -> bool:
        """Check if metadata matches filter."""
        for key, condition in filter_dict.items():
            value = metadata.get(key)

            if isinstance(condition, dict):
                for op, target in condition.items():
                    if op == "$in":
                        if value not in target:
                            return False
                    elif op == "$eq":
                        if value != target:
                            return False
                    elif op == "$gte":
                        if value is None or value < target:
                            return False
                    elif op == "$lte":
                        if value is None or value > target:
                            return False
            else:
                if value != condition:
                    return False

        return True

    def search_by_document(
        self,
        query_embedding: list[float],
        document_id: str,
        top_k: int = 10,
    ) -> dict:
        """Search within a specific document."""
        return self.search(
            query_embedding=query_embedding,
            top_k=top_k,
            filter_dict={"document_id": document_id},
        )

    def search_with_filters(
        self,
        query_embedding: list[float],
        document_ids: Optional[list[str]] = None,
        tags: Optional[list[str]] = None,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        top_k: int = 10,
    ) -> dict:
        """Search with multiple filters."""
        filters = {}

        if document_ids:
            filters["document_id"] = {"$in": document_ids}
        if year_from is not None:
            filters["year"] = {"$gte": year_from}
        if year_to is not None:
            if "year" in filters:
                filters["year"]["$lte"] = year_to
            else:
                filters["year"] = {"$lte": year_to}

        return self.search(
            query_embedding=query_embedding,
            top_k=top_k,
            filter_dict=filters if filters else None,
        )

    def get_by_ids(self, chunk_ids: list[str]) -> dict:
        """Get embeddings by chunk IDs."""
        result_ids = []
        result_embeddings = []
        result_metadatas = []
        result_documents = []

        for chunk_id in chunk_ids:
            if chunk_id in self._ids:
                idx = self._ids.index(chunk_id)
                result_ids.append(chunk_id)
                result_embeddings.append(self._embeddings[idx])
                result_metadatas.append(self._metadatas[idx])
                result_documents.append(self._documents[idx])

        return {
            "ids": result_ids,
            "embeddings": result_embeddings,
            "metadatas": result_metadatas,
            "documents": result_documents,
        }

    def delete_by_document(self, document_id: str) -> None:
        """Delete all embeddings for a document."""
        indices_to_remove = []
        for i, metadata in enumerate(self._metadatas):
            if metadata.get("document_id") == document_id:
                indices_to_remove.append(i)

        # Remove in reverse order to preserve indices
        for i in reversed(indices_to_remove):
            del self._ids[i]
            del self._embeddings[i]
            del self._metadatas[i]
            del self._documents[i]

        self._save()

    def delete_by_ids(self, chunk_ids: list[str]) -> None:
        """Delete embeddings by chunk IDs."""
        for chunk_id in chunk_ids:
            if chunk_id in self._ids:
                idx = self._ids.index(chunk_id)
                del self._ids[idx]
                del self._embeddings[idx]
                del self._metadatas[idx]
                del self._documents[idx]

        self._save()

    def count(self) -> int:
        """Get total number of embeddings."""
        return len(self._ids)

    def count_by_document(self, document_id: str) -> int:
        """Count embeddings for a document."""
        count = 0
        for metadata in self._metadatas:
            if metadata.get("document_id") == document_id:
                count += 1
        return count
