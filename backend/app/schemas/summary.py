"""Summary schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.models.summary import SummaryType


class SummaryRequest(BaseModel):
    """Schema for single document summary request."""
    document_id: str
    focus_topics: Optional[list[str]] = None
    max_length: Optional[int] = Field(default=2000, ge=100, le=10000)


class CrossPaperSummaryRequest(BaseModel):
    """Schema for cross-paper summary request."""
    document_ids: list[str] = Field(..., min_length=2, max_length=20)
    comparison_aspects: Optional[list[str]] = Field(
        default=None,
        description="Aspects to compare across papers (e.g., methodology, findings)"
    )
    max_length: Optional[int] = Field(default=3000, ge=200, le=15000)


class LastDocumentAnalysisRequest(BaseModel):
    """Schema for last-document analysis request."""
    document_id: str = Field(..., description="ID of the newest document to analyze")
    compare_to_document_ids: Optional[list[str]] = Field(
        default=None,
        description="Specific documents to compare against. If None, compare to all."
    )
    novelty_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Similarity threshold below which content is considered novel"
    )


class SummaryCitation(BaseModel):
    """Citation in summary."""
    document_id: str
    document_title: Optional[str] = None
    section_path: Optional[str] = None
    page_start: int
    page_end: int


class SummaryResponse(BaseModel):
    """Schema for summary response."""
    id: str
    summary_type: SummaryType
    document_ids: list[str]
    content: str
    citations: list[SummaryCitation]
    created_at: datetime

    class Config:
        from_attributes = True
