"""Celery tasks for background processing."""

import logging
from celery import current_task

from app.workers.celery_app import celery_app
from app.database import get_db_context
from app.services.ingestion_service import IngestionService
from app.services.summary_service import SummaryService
from app.schemas.summary import (
    SummaryRequest,
    CrossPaperSummaryRequest,
    LastDocumentAnalysisRequest,
)

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
)
def process_document_task(self, job_id: str) -> dict:
    """
    Background task to process a document.

    Args:
        job_id: ID of the ingestion job

    Returns:
        Result dictionary with status and details
    """
    logger.info(f"Starting document processing for job {job_id}")

    def progress_callback(progress: float, step: str):
        """Update task state with progress."""
        self.update_state(
            state="PROGRESS",
            meta={"progress": progress, "step": step},
        )

    try:
        with get_db_context() as db:
            service = IngestionService(db)
            success = service.process_document(
                job_id=job_id,
                progress_callback=progress_callback,
            )

            if success:
                return {
                    "status": "completed",
                    "job_id": job_id,
                    "message": "Document processed successfully",
                }
            else:
                return {
                    "status": "failed",
                    "job_id": job_id,
                    "message": "Document processing failed",
                }

    except Exception as e:
        logger.exception(f"Error processing document for job {job_id}: {e}")
        raise


@celery_app.task(bind=True)
def generate_document_summary_task(
    self,
    document_id: str,
    focus_topics: list[str] | None = None,
    max_length: int = 2000,
) -> dict:
    """
    Background task to generate a document summary.

    Args:
        document_id: ID of the document to summarize
        focus_topics: Optional topics to focus on
        max_length: Maximum summary length

    Returns:
        Summary result dictionary
    """
    logger.info(f"Generating summary for document {document_id}")

    try:
        with get_db_context() as db:
            service = SummaryService(db)
            request = SummaryRequest(
                document_id=document_id,
                focus_topics=focus_topics,
                max_length=max_length,
            )
            result = service.summarize_document(request)

            return {
                "status": "completed",
                "summary_id": result.id,
                "content": result.content,
            }

    except Exception as e:
        logger.exception(f"Error generating summary for document {document_id}: {e}")
        raise


@celery_app.task(bind=True)
def generate_cross_paper_summary_task(
    self,
    document_ids: list[str],
    comparison_aspects: list[str] | None = None,
    max_length: int = 3000,
) -> dict:
    """
    Background task to generate a cross-paper summary.

    Args:
        document_ids: IDs of documents to compare
        comparison_aspects: Optional aspects to compare
        max_length: Maximum summary length

    Returns:
        Summary result dictionary
    """
    logger.info(f"Generating cross-paper summary for {len(document_ids)} documents")

    try:
        with get_db_context() as db:
            service = SummaryService(db)
            request = CrossPaperSummaryRequest(
                document_ids=document_ids,
                comparison_aspects=comparison_aspects,
                max_length=max_length,
            )
            result = service.cross_paper_summary(request)

            return {
                "status": "completed",
                "summary_id": result.id,
                "content": result.content,
            }

    except Exception as e:
        logger.exception(f"Error generating cross-paper summary: {e}")
        raise


@celery_app.task(bind=True)
def analyze_last_document_task(
    self,
    document_id: str,
    compare_to_document_ids: list[str] | None = None,
    novelty_threshold: float = 0.7,
) -> dict:
    """
    Background task to analyze novelty in last document.

    Args:
        document_id: ID of the new document to analyze
        compare_to_document_ids: Optional specific documents to compare against
        novelty_threshold: Similarity threshold for novelty detection

    Returns:
        Analysis result dictionary
    """
    logger.info(f"Analyzing novelty for document {document_id}")

    try:
        with get_db_context() as db:
            service = SummaryService(db)
            request = LastDocumentAnalysisRequest(
                document_id=document_id,
                compare_to_document_ids=compare_to_document_ids,
                novelty_threshold=novelty_threshold,
            )
            result = service.analyze_last_document(request)

            return {
                "status": "completed",
                "summary_id": result.id,
                "content": result.content,
            }

    except Exception as e:
        logger.exception(f"Error analyzing document {document_id}: {e}")
        raise
