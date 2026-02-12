"""Ingestion job API routes."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingestion_job import JobStatus
from app.repositories.job_repo import JobRepository
from app.schemas.job import JobResponse, JobListResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=JobListResponse)
async def list_jobs(
    status: Optional[JobStatus] = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List all ingestion jobs."""
    job_repo = JobRepository(db)
    jobs = job_repo.get_all(status=status, limit=limit)

    return JobListResponse(
        jobs=[JobResponse.model_validate(j) for j in jobs],
        total=len(jobs),
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific job by ID."""
    job_repo = JobRepository(db)
    job = job_repo.get_by_id(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResponse.model_validate(job)


@router.get("/document/{document_id}", response_model=JobListResponse)
async def get_document_jobs(
    document_id: str,
    db: Session = Depends(get_db),
):
    """Get all jobs for a specific document."""
    job_repo = JobRepository(db)
    jobs = job_repo.get_by_document(document_id)

    return JobListResponse(
        jobs=[JobResponse.model_validate(j) for j in jobs],
        total=len(jobs),
    )
