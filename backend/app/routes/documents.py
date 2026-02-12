"""Document API routes."""

import os
import logging
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, get_db_context
from app.models.document import DocumentStatus
from app.services.document_service import DocumentService
from app.services.ingestion_service import IngestionService
from app.repositories.chunk_repo import ChunkRepository
from app.schemas.document import (
    DocumentResponse,
    DocumentListResponse,
    DocumentUpdate,
)
from app.schemas.chunk import ChunkResponse, ChunkListResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


def process_document_sync(job_id: str):
    """Process document synchronously (used when Celery is not available)."""
    try:
        with get_db_context() as db:
            service = IngestionService(db)
            service.process_document(job_id=job_id)
            logger.info(f"Document processed synchronously for job {job_id}")
    except Exception as e:
        logger.exception(f"Error processing document for job {job_id}: {e}")


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    authors: Optional[str] = Form(None),  # Comma-separated
    year: Optional[int] = Form(None),
    tags: Optional[str] = Form(None),  # Comma-separated
    db: Session = Depends(get_db),
):
    """Upload a PDF document for processing."""
    # Validate file
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Check file size
    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size is {settings.MAX_FILE_SIZE / 1024 / 1024}MB",
        )

    # Parse form fields
    author_list = None
    if authors:
        author_list = [a.strip() for a in authors.split(",") if a.strip()]

    tag_list = None
    if tags:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]

    try:
        # Save file
        document_service = DocumentService(db)
        file_path = document_service.save_uploaded_file(content, file.filename)

        # Create document record
        document = document_service.create_document(
            file_path=file_path,
            filename=file.filename,
            title=title,
            authors=author_list,
            year=year,
            tags=tag_list,
        )

        # Create ingestion job
        ingestion_service = IngestionService(db)
        job = ingestion_service.create_ingestion_job(document.id)

        # Try Celery first, fall back to synchronous processing
        use_celery = False
        try:
            # Quick check if Redis is available
            import redis
            r = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
            r.ping()
            use_celery = True
        except Exception:
            pass

        if use_celery:
            try:
                from app.workers.tasks import process_document_task
                task = process_document_task.delay(job.id)
                job.celery_task_id = task.id
                db.commit()
                logger.info(f"Document queued for Celery processing: {job.id}")
            except Exception as celery_error:
                logger.warning(f"Celery task failed, processing synchronously: {celery_error}")
                background_tasks.add_task(process_document_sync, str(job.id))
        else:
            logger.info("Redis not available, processing synchronously")
            background_tasks.add_task(process_document_sync, str(job.id))
            logger.info(f"Document queued for background processing: {job.id}")

        return DocumentResponse(
            id=document.id,
            filename=document.filename,
            title=document.title,
            authors=document.authors,
            year=document.year,
            tags=document.tags,
            uploaded_at=document.uploaded_at,
            status=document.status,
            num_pages=document.num_pages,
            file_hash=document.file_hash,
            chunk_count=0,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Clean up file if it was saved
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[DocumentStatus] = None,
    db: Session = Depends(get_db),
):
    """List all documents with pagination."""
    document_service = DocumentService(db)
    documents, total = document_service.list_documents(
        page=page,
        page_size=page_size,
        status=status,
    )

    # Get chunk counts
    chunk_repo = ChunkRepository(db)
    responses = []
    for doc in documents:
        chunk_count = chunk_repo.count_by_document(doc.id)
        responses.append(DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            title=doc.title,
            authors=doc.authors,
            year=doc.year,
            tags=doc.tags,
            uploaded_at=doc.uploaded_at,
            status=doc.status,
            num_pages=doc.num_pages,
            file_hash=doc.file_hash,
            chunk_count=chunk_count,
        ))

    total_pages = (total + page_size - 1) // page_size

    return DocumentListResponse(
        documents=responses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific document by ID."""
    document_service = DocumentService(db)
    result = document_service.get_document_with_chunk_count(document_id)

    if not result:
        raise HTTPException(status_code=404, detail="Document not found")

    document, chunk_count = result

    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        title=document.title,
        authors=document.authors,
        year=document.year,
        tags=document.tags,
        uploaded_at=document.uploaded_at,
        status=document.status,
        num_pages=document.num_pages,
        file_hash=document.file_hash,
        chunk_count=chunk_count,
    )


@router.patch("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: str,
    update: DocumentUpdate,
    db: Session = Depends(get_db),
):
    """Update document metadata."""
    document_service = DocumentService(db)
    document = document_service.update_document(
        document_id=document_id,
        title=update.title,
        authors=update.authors,
        year=update.year,
        tags=update.tags,
    )

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    chunk_repo = ChunkRepository(db)
    chunk_count = chunk_repo.count_by_document(document.id)

    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        title=document.title,
        authors=document.authors,
        year=document.year,
        tags=document.tags,
        uploaded_at=document.uploaded_at,
        status=document.status,
        num_pages=document.num_pages,
        file_hash=document.file_hash,
        chunk_count=chunk_count,
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
):
    """Delete a document and all associated data."""
    document_service = DocumentService(db)
    success = document_service.delete_document(document_id)

    if not success:
        raise HTTPException(status_code=404, detail="Document not found")

    return {"message": "Document deleted successfully"}


@router.get("/{document_id}/chunks", response_model=ChunkListResponse)
async def get_document_chunks(
    document_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Get chunks for a document with pagination."""
    # Verify document exists
    document_service = DocumentService(db)
    document = document_service.get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    chunk_repo = ChunkRepository(db)
    chunks, total = chunk_repo.get_by_document(
        document_id=document_id,
        page=page,
        page_size=page_size,
    )

    total_pages = (total + page_size - 1) // page_size

    return ChunkListResponse(
        chunks=[ChunkResponse.model_validate(c) for c in chunks],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
