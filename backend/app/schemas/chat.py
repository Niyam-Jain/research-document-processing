"""Chat schemas."""

from typing import Optional
from pydantic import BaseModel, Field


class ChatFilters(BaseModel):
    """Chat retrieval filters."""
    document_ids: Optional[list[str]] = None
    tags: Optional[list[str]] = None


class ChatRequest(BaseModel):
    """Schema for chat request."""
    message: str = Field(..., min_length=1, max_length=5000)
    conversation_id: Optional[str] = None
    filters: Optional[ChatFilters] = None
    top_k: int = Field(default=10, ge=1, le=30)
    include_sources: bool = True


class Citation(BaseModel):
    """Citation in chat response."""
    chunk_id: str
    document_id: str
    document_title: Optional[str] = None
    document_filename: str
    section_path: Optional[str] = None
    section_title: Optional[str] = None
    page_start: int
    page_end: int
    text_preview: str = Field(..., description="Truncated chunk text for preview")
    relevance_score: float


class ChatResponse(BaseModel):
    """Schema for chat response."""
    message: str
    conversation_id: str
    citations: list[Citation]
    sources_used: int
