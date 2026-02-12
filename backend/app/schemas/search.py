"""Search schemas."""

from typing import Optional
from pydantic import BaseModel, Field


class SearchFilters(BaseModel):
    """Search filters."""
    document_ids: Optional[list[str]] = None
    tags: Optional[list[str]] = None
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    section_path: Optional[str] = None


class SearchRequest(BaseModel):
    """Schema for search request."""
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=10, ge=1, le=50)
    filters: Optional[SearchFilters] = None
    topic_focus: Optional[str] = Field(
        default=None,
        description="Optional topic to focus retrieval on"
    )
    include_text: bool = Field(
        default=True,
        description="Include chunk text in results"
    )


class SearchResult(BaseModel):
    """Single search result."""
    chunk_id: str
    document_id: str
    document_title: Optional[str] = None
    document_filename: str
    section_path: Optional[str] = None
    section_title: Optional[str] = None
    page_start: int
    page_end: int
    text: Optional[str] = None
    score: float
    token_count: int


class SearchResponse(BaseModel):
    """Schema for search response."""
    query: str
    results: list[SearchResult]
    total_results: int
    filters_applied: Optional[SearchFilters] = None
