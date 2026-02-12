"""Job repository for data access."""

from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models.ingestion_job import IngestionJob, JobStatus


class JobRepository:
    """Repository for ingestion job operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, job: IngestionJob) -> IngestionJob:
        """Create a new ingestion job."""
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_by_id(self, job_id: str) -> Optional[IngestionJob]:
        """Get job by ID."""
        return self.db.query(IngestionJob).filter(IngestionJob.id == job_id).first()

    def get_by_document(self, document_id: str) -> list[IngestionJob]:
        """Get all jobs for a document."""
        return (
            self.db.query(IngestionJob)
            .filter(IngestionJob.document_id == document_id)
            .order_by(IngestionJob.created_at.desc())
            .all()
        )

    def get_latest_by_document(self, document_id: str) -> Optional[IngestionJob]:
        """Get the latest job for a document."""
        return (
            self.db.query(IngestionJob)
            .filter(IngestionJob.document_id == document_id)
            .order_by(IngestionJob.created_at.desc())
            .first()
        )

    def get_all(
        self,
        status: Optional[JobStatus] = None,
        limit: int = 100,
    ) -> list[IngestionJob]:
        """Get all jobs, optionally filtered by status."""
        query = self.db.query(IngestionJob)
        if status:
            query = query.filter(IngestionJob.status == status)
        return query.order_by(IngestionJob.created_at.desc()).limit(limit).all()

    def update_progress(
        self,
        job_id: str,
        progress: float,
        current_step: Optional[str] = None,
        processed_pages: Optional[int] = None,
        processed_chunks: Optional[int] = None,
    ) -> Optional[IngestionJob]:
        """Update job progress."""
        job = self.get_by_id(job_id)
        if job:
            job.progress = progress
            if current_step:
                job.current_step = current_step
            if processed_pages is not None:
                job.processed_pages = processed_pages
            if processed_chunks is not None:
                job.processed_chunks = processed_chunks
            self.db.commit()
            self.db.refresh(job)
        return job

    def update_status(
        self,
        job_id: str,
        status: JobStatus,
        error_message: Optional[str] = None,
    ) -> Optional[IngestionJob]:
        """Update job status."""
        job = self.get_by_id(job_id)
        if job:
            job.status = status
            if status == JobStatus.PROCESSING and not job.started_at:
                job.started_at = datetime.utcnow()
            elif status in (JobStatus.COMPLETED, JobStatus.FAILED):
                job.completed_at = datetime.utcnow()
            if error_message:
                job.error_message = error_message
            self.db.commit()
            self.db.refresh(job)
        return job

    def set_totals(
        self,
        job_id: str,
        total_pages: int,
        total_chunks: Optional[int] = None,
    ) -> Optional[IngestionJob]:
        """Set total counts for a job."""
        job = self.get_by_id(job_id)
        if job:
            job.total_pages = total_pages
            if total_chunks is not None:
                job.total_chunks = total_chunks
            self.db.commit()
            self.db.refresh(job)
        return job
