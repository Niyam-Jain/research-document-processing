"""Job schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.ingestion_job import JobStatus


class JobResponse(BaseModel):
    """Schema for job response."""
    id: str
    document_id: str
    status: JobStatus
    progress: float
    current_step: Optional[str] = None
    total_pages: Optional[int] = None
    processed_pages: int
    total_chunks: Optional[int] = None
    processed_chunks: int
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    """Schema for job list response."""
    jobs: list[JobResponse]
    total: int
