"""Document repository for data access."""

from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk


class DocumentRepository:
    """Repository for document operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, document: Document) -> Document:
        """Create a new document."""
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def get_by_id(self, document_id: str) -> Optional[Document]:
        """Get document by ID."""
        return self.db.query(Document).filter(Document.id == document_id).first()

    def get_by_hash(self, file_hash: str) -> Optional[Document]:
        """Get document by file hash."""
        return self.db.query(Document).filter(Document.file_hash == file_hash).first()

    def get_all(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[DocumentStatus] = None,
        tags: Optional[list[str]] = None,
    ) -> tuple[list[Document], int]:
        """Get all documents with pagination and filtering."""
        query = self.db.query(Document)

        if status:
            query = query.filter(Document.status == status)

        # Note: Tag filtering would need JSON operations for SQLite/PostgreSQL
        # For now, we do basic filtering

        total = query.count()
        documents = (
            query.order_by(Document.uploaded_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return documents, total

    def get_with_chunk_count(self, document_id: str) -> Optional[tuple[Document, int]]:
        """Get document with its chunk count."""
        document = self.get_by_id(document_id)
        if not document:
            return None
        chunk_count = (
            self.db.query(func.count(Chunk.id))
            .filter(Chunk.document_id == document_id)
            .scalar()
        )
        return document, chunk_count

    def update(self, document: Document) -> Document:
        """Update a document."""
        self.db.commit()
        self.db.refresh(document)
        return document

    def update_status(
        self, document_id: str, status: DocumentStatus
    ) -> Optional[Document]:
        """Update document status."""
        document = self.get_by_id(document_id)
        if document:
            document.status = status
            self.db.commit()
            self.db.refresh(document)
        return document

    def delete(self, document_id: str) -> bool:
        """Delete a document."""
        document = self.get_by_id(document_id)
        if document:
            self.db.delete(document)
            self.db.commit()
            return True
        return False

    def get_all_ids(self, exclude_id: Optional[str] = None) -> list[str]:
        """Get all document IDs, optionally excluding one."""
        query = self.db.query(Document.id).filter(
            Document.status == DocumentStatus.COMPLETED
        )
        if exclude_id:
            query = query.filter(Document.id != exclude_id)
        return [row[0] for row in query.all()]
