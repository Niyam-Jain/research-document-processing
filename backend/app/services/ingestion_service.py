"""Document ingestion service with resumable processing."""

import logging
from typing import Optional, Callable
from uuid import uuid4
from sqlalchemy.orm import Session

from app.config import settings
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk
from app.models.ingestion_job import IngestionJob, JobStatus
from app.repositories.document_repo import DocumentRepository
from app.repositories.chunk_repo import ChunkRepository
from app.repositories.job_repo import JobRepository
from app.services.pdf_service import PDFService
from app.services.chunking_service import ChunkingService, ChunkData
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService

logger = logging.getLogger(__name__)


class IngestionService:
    """Service for document ingestion with batching and resumability."""

    def __init__(self, db: Session):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.chunk_repo = ChunkRepository(db)
        self.job_repo = JobRepository(db)
        self.pdf_service = PDFService()
        self.chunking_service = ChunkingService()
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()

    def create_ingestion_job(self, document_id: str) -> IngestionJob:
        """Create a new ingestion job for a document."""
        job = IngestionJob(
            id=str(uuid4()),
            document_id=document_id,
            status=JobStatus.QUEUED,
        )
        return self.job_repo.create(job)

    def process_document(
        self,
        job_id: str,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> bool:
        """
        Process a document: extract, chunk, embed, and store.

        Args:
            job_id: ID of the ingestion job
            progress_callback: Optional callback for progress updates

        Returns:
            True if successful, False otherwise
        """
        job = self.job_repo.get_by_id(job_id)
        if not job:
            logger.error(f"Job {job_id} not found")
            return False

        document = self.document_repo.get_by_id(job.document_id)
        if not document:
            logger.error(f"Document {job.document_id} not found")
            self._fail_job(job_id, "Document not found")
            return False

        try:
            # Update status to processing
            self.job_repo.update_status(job_id, JobStatus.PROCESSING)
            self.document_repo.update_status(document.id, DocumentStatus.PROCESSING)

            # Get page count
            total_pages = self.pdf_service.get_page_count(document.file_path)
            self.job_repo.set_totals(job_id, total_pages)

            # Check for resumable state
            last_chunk_index = self.chunk_repo.get_last_chunk_index(document.id)
            start_index = last_chunk_index + 1 if last_chunk_index >= 0 else 0

            # Process pages in batches
            batch_size = settings.PDF_BATCH_SIZE
            all_chunks: list[ChunkData] = []

            for start_page in range(0, total_pages, batch_size):
                end_page = min(start_page + batch_size, total_pages)

                # Extract pages
                pages = list(self.pdf_service.extract_pages_batch(
                    document.file_path,
                    start_page,
                    end_page,
                ))

                # Chunk this batch
                batch_chunks = self.chunking_service.chunk_document(
                    pages=pages,
                    start_index=start_index + len(all_chunks),
                )
                all_chunks.extend(batch_chunks)

                # Update progress
                progress = end_page / total_pages * 0.5  # First 50% for extraction
                self.job_repo.update_progress(
                    job_id,
                    progress=progress,
                    current_step=f"Extracting pages {start_page + 1}-{end_page}",
                    processed_pages=end_page,
                )

                if progress_callback:
                    progress_callback(progress, f"Extracted pages {start_page + 1}-{end_page}")

            # Update job with chunk count
            self.job_repo.set_totals(job_id, total_pages, len(all_chunks))

            # Generate embeddings in batches
            chunk_texts = [chunk.text for chunk in all_chunks]
            embeddings = []

            for i in range(0, len(chunk_texts), settings.EMBEDDING_BATCH_SIZE):
                batch_texts = chunk_texts[i:i + settings.EMBEDDING_BATCH_SIZE]
                batch_embeddings = self.embedding_service.embed_texts(batch_texts)
                embeddings.extend(batch_embeddings)

                # Update progress
                progress = 0.5 + (i + len(batch_texts)) / len(chunk_texts) * 0.4
                self.job_repo.update_progress(
                    job_id,
                    progress=progress,
                    current_step=f"Generating embeddings {i + 1}-{i + len(batch_texts)}",
                    processed_chunks=i + len(batch_texts),
                )

                if progress_callback:
                    progress_callback(progress, f"Generated embeddings {i + 1}-{i + len(batch_texts)}")

            # Store chunks in database
            db_chunks = []
            for chunk_data in all_chunks:
                chunk = Chunk(
                    id=str(uuid4()),
                    document_id=document.id,
                    chunk_index=chunk_data.chunk_index,
                    section_path=chunk_data.section_path,
                    section_title=chunk_data.section_title,
                    page_start=chunk_data.page_start,
                    page_end=chunk_data.page_end,
                    text=chunk_data.text,
                    token_count=chunk_data.token_count,
                )
                db_chunks.append(chunk)

            self.chunk_repo.create_batch(db_chunks)

            # Store embeddings in vector store
            chunk_ids = [chunk.id for chunk in db_chunks]
            metadatas = [
                {
                    "document_id": document.id,
                    "chunk_index": chunk.chunk_index,
                    "section_path": chunk.section_path or "",
                    "section_title": chunk.section_title or "",
                    "page_start": chunk.page_start,
                    "page_end": chunk.page_end,
                    "year": document.year or 0,
                    "tags": ",".join(document.tags) if document.tags else "",
                }
                for chunk in db_chunks
            ]

            self.vector_store.add_embeddings(
                chunk_ids=chunk_ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=chunk_texts,
            )

            # Mark as complete
            self.job_repo.update_progress(
                job_id,
                progress=1.0,
                current_step="Complete",
                processed_chunks=len(db_chunks),
            )
            self.job_repo.update_status(job_id, JobStatus.COMPLETED)
            self.document_repo.update_status(document.id, DocumentStatus.COMPLETED)

            if progress_callback:
                progress_callback(1.0, "Ingestion complete")

            logger.info(
                f"Successfully processed document {document.id}: "
                f"{total_pages} pages, {len(db_chunks)} chunks"
            )
            return True

        except Exception as e:
            logger.exception(f"Error processing document {document.id}: {e}")
            self._fail_job(job_id, str(e))
            self.document_repo.update_status(document.id, DocumentStatus.FAILED)
            return False

    def _fail_job(self, job_id: str, error_message: str) -> None:
        """Mark a job as failed."""
        self.job_repo.update_status(
            job_id,
            JobStatus.FAILED,
            error_message=error_message,
        )

    def get_job_status(self, job_id: str) -> Optional[IngestionJob]:
        """Get job status."""
        return self.job_repo.get_by_id(job_id)

    def get_document_jobs(self, document_id: str) -> list[IngestionJob]:
        """Get all jobs for a document."""
        return self.job_repo.get_by_document(document_id)
