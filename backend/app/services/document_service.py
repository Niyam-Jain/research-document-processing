"""Document management service."""

import os
import shutil
from typing import Optional
from uuid import uuid4
from sqlalchemy.orm import Session

from app.config import settings
from app.models.document import Document, DocumentStatus
from app.repositories.document_repo import DocumentRepository
from app.repositories.chunk_repo import ChunkRepository
from app.services.pdf_service import PDFService
from app.services.vector_store_service import VectorStoreService


class DocumentService:
    """Service for document management."""

    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.chunk_repo = ChunkRepository(db)
        self.pdf_service = PDFService()
        self.vector_store = VectorStoreService()

    def create_document(
        self,
        file_path: str,
        filename: str,
        title: Optional[str] = None,
        authors: Optional[list[str]] = None,
        year: Optional[int] = None,
        tags: Optional[list[str]] = None,
    ) -> Document:
        """Create a new document record."""
        # Extract metadata from PDF
        metadata = self.pdf_service.extract_metadata(file_path)

        # Check for duplicate by hash
        existing = self.document_repo.get_by_hash(metadata.file_hash)
        if existing:
            raise ValueError(f"Document already exists with ID: {existing.id}")

        # Create document record
        document = Document(
            id=str(uuid4()),
            filename=filename,
            title=title or metadata.title,
            authors=authors or metadata.authors,
            year=year or metadata.year,
            tags=tags or [],
            status=DocumentStatus.PENDING,
            num_pages=metadata.num_pages,
            file_hash=metadata.file_hash,
            file_path=file_path,
        )

        return self.document_repo.create(document)

    def save_uploaded_file(
        self,
        file_content: bytes,
        filename: str,
    ) -> str:
        """Save uploaded file to storage."""
        # Ensure upload directory exists
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

        # Generate unique filename
        file_id = str(uuid4())
        safe_filename = f"{file_id}_{filename}"
        file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)

        # Write file
        with open(file_path, "wb") as f:
            f.write(file_content)

        return file_path

    def get_document(self, document_id: str) -> Optional[Document]:
        """Get document by ID."""
        return self.document_repo.get_by_id(document_id)

    def get_document_with_chunk_count(
        self,
        document_id: str,
    ) -> Optional[tuple[Document, int]]:
        """Get document with chunk count."""
        return self.document_repo.get_with_chunk_count(document_id)

    def list_documents(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[DocumentStatus] = None,
        tags: Optional[list[str]] = None,
    ) -> tuple[list[Document], int]:
        """List documents with pagination."""
        return self.document_repo.get_all(
            page=page,
            page_size=page_size,
            status=status,
            tags=tags,
        )

    def update_document(
        self,
        document_id: str,
        title: Optional[str] = None,
        authors: Optional[list[str]] = None,
        year: Optional[int] = None,
        tags: Optional[list[str]] = None,
    ) -> Optional[Document]:
        """Update document metadata."""
        document = self.document_repo.get_by_id(document_id)
        if not document:
            return None

        if title is not None:
            document.title = title
        if authors is not None:
            document.authors = authors
        if year is not None:
            document.year = year
        if tags is not None:
            document.tags = tags

        return self.document_repo.update(document)

    def delete_document(self, document_id: str) -> bool:
        """Delete a document and all associated data."""
        document = self.document_repo.get_by_id(document_id)
        if not document:
            return False

        # Delete from vector store
        self.vector_store.delete_by_document(document_id)

        # Delete file
        if document.file_path and os.path.exists(document.file_path):
            os.remove(document.file_path)

        # Delete from database (cascades to chunks and jobs)
        return self.document_repo.delete(document_id)

    def get_all_document_ids(
        self,
        exclude_id: Optional[str] = None,
    ) -> list[str]:
        """Get all completed document IDs."""
        return self.document_repo.get_all_ids(exclude_id=exclude_id)
