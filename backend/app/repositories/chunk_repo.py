"""Chunk repository for data access."""

from typing import Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.chunk import Chunk


class ChunkRepository:
    """Repository for chunk operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, chunk: Chunk) -> Chunk:
        """Create a new chunk."""
        self.db.add(chunk)
        self.db.commit()
        self.db.refresh(chunk)
        return chunk

    def create_batch(self, chunks: list[Chunk]) -> list[Chunk]:
        """Create multiple chunks in batch."""
        self.db.add_all(chunks)
        self.db.commit()
        for chunk in chunks:
            self.db.refresh(chunk)
        return chunks

    def get_by_id(self, chunk_id: str) -> Optional[Chunk]:
        """Get chunk by ID."""
        return self.db.query(Chunk).filter(Chunk.id == chunk_id).first()

    def get_by_ids(self, chunk_ids: list[str]) -> list[Chunk]:
        """Get multiple chunks by IDs."""
        return self.db.query(Chunk).filter(Chunk.id.in_(chunk_ids)).all()

    def get_by_document(
        self,
        document_id: str,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[Chunk], int]:
        """Get chunks for a document with pagination."""
        query = self.db.query(Chunk).filter(Chunk.document_id == document_id)
        total = query.count()
        chunks = (
            query.order_by(Chunk.chunk_index)
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return chunks, total

    def get_all_for_document(self, document_id: str) -> list[Chunk]:
        """Get all chunks for a document."""
        return (
            self.db.query(Chunk)
            .filter(Chunk.document_id == document_id)
            .order_by(Chunk.chunk_index)
            .all()
        )

    def count_by_document(self, document_id: str) -> int:
        """Count chunks for a document."""
        return (
            self.db.query(func.count(Chunk.id))
            .filter(Chunk.document_id == document_id)
            .scalar()
        )

    def delete_by_document(self, document_id: str) -> int:
        """Delete all chunks for a document."""
        count = (
            self.db.query(Chunk)
            .filter(Chunk.document_id == document_id)
            .delete()
        )
        self.db.commit()
        return count

    def get_last_chunk_index(self, document_id: str) -> int:
        """Get the last chunk index for a document (for resumable processing)."""
        result = (
            self.db.query(func.max(Chunk.chunk_index))
            .filter(Chunk.document_id == document_id)
            .scalar()
        )
        return result if result is not None else -1
