"""Chunk schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ChunkResponse(BaseModel):
    """Schema for chunk response."""
    id: str
    document_id: str
    chunk_index: int
    section_path: Optional[str] = None
    section_title: Optional[str] = None
    page_start: int
    page_end: int
    text: str
    token_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class ChunkListResponse(BaseModel):
    """Schema for paginated chunk list response."""
    chunks: list[ChunkResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
