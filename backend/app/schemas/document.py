"""Document schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.models.document import DocumentStatus


class DocumentBase(BaseModel):
    """Base document schema."""
    title: Optional[str] = None
    authors: Optional[list[str]] = None
    year: Optional[int] = None
    tags: Optional[list[str]] = None


class DocumentCreate(DocumentBase):
    """Schema for creating a document."""
    pass


class DocumentUpdate(DocumentBase):
    """Schema for updating a document."""
    pass


class DocumentResponse(DocumentBase):
    """Schema for document response."""
    id: str
    filename: str
    uploaded_at: datetime
    status: DocumentStatus
    num_pages: Optional[int] = None
    file_hash: Optional[str] = None
    chunk_count: int = 0

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Schema for paginated document list response."""
    documents: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
