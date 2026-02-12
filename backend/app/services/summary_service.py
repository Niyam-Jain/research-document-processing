"""Summary generation service."""

from typing import Optional
from uuid import uuid4
import google.generativeai as genai
from sqlalchemy.orm import Session
import numpy as np

from app.config import settings
from app.models.summary import Summary, SummaryType
from app.repositories.chunk_repo import ChunkRepository
from app.repositories.document_repo import DocumentRepository
from app.repositories.summary_repo import SummaryRepository
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.schemas.summary import (
    SummaryRequest,
    CrossPaperSummaryRequest,
    LastDocumentAnalysisRequest,
    SummaryResponse,
    SummaryCitation,
)


class SummaryService:
    """Service for generating document summaries."""

    def __init__(self, db: Session):
        self.db = db
        self.chunk_repo = ChunkRepository(db)
        self.document_repo = DocumentRepository(db)
        self.summary_repo = SummaryRepository(db)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        # Configure Gemini
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.llm_model = genai.GenerativeModel(model_name=settings.LLM_MODEL)

    def summarize_document(self, request: SummaryRequest) -> SummaryResponse:
        """Generate a summary for a single document."""
        document = self.document_repo.get_by_id(request.document_id)
        if not document:
            raise ValueError(f"Document {request.document_id} not found")

        # Get all chunks for the document
        chunks = self.chunk_repo.get_all_for_document(request.document_id)
        if not chunks:
            raise ValueError(f"No chunks found for document {request.document_id}")

        # If focus topics, use semantic search to get relevant chunks
        if request.focus_topics:
            query = " ".join(request.focus_topics)
            query_embedding = self.embedding_service.embed_text(query)
            results = self.vector_store.search_by_document(
                query_embedding=query_embedding,
                document_id=request.document_id,
                top_k=20,
            )
            relevant_chunk_ids = set(results["ids"])
            chunks = [c for c in chunks if c.id in relevant_chunk_ids]

        # Sample chunks if too many (to fit in context)
        max_chunks = 30
        if len(chunks) > max_chunks:
            # Sample evenly across the document
            step = len(chunks) // max_chunks
            chunks = [chunks[i] for i in range(0, len(chunks), step)][:max_chunks]

        # Build context
        context_parts = []
        citations = []

        for chunk in chunks:
            section = chunk.section_title or chunk.section_path or ""
            pages = f"p.{chunk.page_start + 1}-{chunk.page_end + 1}"
            context_parts.append(f"[{section}] ({pages}):\n{chunk.text}")

            citations.append(SummaryCitation(
                document_id=document.id,
                document_title=document.title,
                section_path=chunk.section_path,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
            ))

        context = "\n\n".join(context_parts)
        doc_name = document.title or document.filename

        focus_instruction = ""
        if request.focus_topics:
            focus_instruction = f"\nFocus especially on these topics: {', '.join(request.focus_topics)}"

        prompt = f"""Summarize the following research document: "{doc_name}"
{focus_instruction}

Document content:
{context}

Provide a comprehensive summary covering:
1. Main research question/objective
2. Methodology
3. Key findings
4. Conclusions and implications

Keep the summary under {request.max_length} words."""

        response = self.llm_model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,
                max_output_tokens=request.max_length,
            ),
        )

        summary_content = response.text

        # Store summary
        summary = Summary(
            id=str(uuid4()),
            summary_type=SummaryType.DOCUMENT,
            document_ids=[request.document_id],
            content=summary_content,
            citations=[c.model_dump() for c in citations],
        )
        self.summary_repo.create(summary)

        return SummaryResponse(
            id=summary.id,
            summary_type=SummaryType.DOCUMENT,
            document_ids=[request.document_id],
            content=summary_content,
            citations=citations,
            created_at=summary.created_at,
        )

    def cross_paper_summary(
        self,
        request: CrossPaperSummaryRequest,
    ) -> SummaryResponse:
        """Generate a comparative summary across multiple papers."""
        # Get documents
        documents = []
        for doc_id in request.document_ids:
            doc = self.document_repo.get_by_id(doc_id)
            if doc:
                documents.append(doc)

        if len(documents) < 2:
            raise ValueError("Need at least 2 valid documents for cross-paper summary")

        # Get key chunks from each document
        all_chunks = []
        all_citations = []

        for doc in documents:
            chunks = self.chunk_repo.get_all_for_document(doc.id)
            # Sample key chunks (beginning, middle, end of document)
            if len(chunks) > 10:
                sampled = [chunks[0], chunks[len(chunks)//4], chunks[len(chunks)//2],
                          chunks[3*len(chunks)//4], chunks[-1]]
                # Add more if comparison aspects specified
                if request.comparison_aspects:
                    query = " ".join(request.comparison_aspects)
                    query_embedding = self.embedding_service.embed_text(query)
                    results = self.vector_store.search_by_document(
                        query_embedding=query_embedding,
                        document_id=doc.id,
                        top_k=5,
                    )
                    aspect_chunks = self.chunk_repo.get_by_ids(results["ids"])
                    sampled.extend(aspect_chunks)
                chunks = sampled

            for chunk in chunks[:10]:  # Limit per document
                all_chunks.append((doc, chunk))
                all_citations.append(SummaryCitation(
                    document_id=doc.id,
                    document_title=doc.title,
                    section_path=chunk.section_path,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                ))

        # Build context
        context_parts = []
        for doc, chunk in all_chunks:
            doc_name = doc.title or doc.filename
            section = chunk.section_title or ""
            context_parts.append(f"[{doc_name}] {section}:\n{chunk.text}")

        context = "\n\n".join(context_parts)

        aspect_instruction = ""
        if request.comparison_aspects:
            aspect_instruction = f"\nCompare specifically on these aspects: {', '.join(request.comparison_aspects)}"

        doc_names = [d.title or d.filename for d in documents]
        prompt = f"""Compare and synthesize the following research papers:
{', '.join(doc_names)}
{aspect_instruction}

Document excerpts:
{context}

Provide a structured comparison covering:
1. Research objectives of each paper
2. Methodological approaches
3. Key findings from each
4. Points of agreement and disagreement
5. How these papers complement each other
6. Overall synthesis and implications

Keep under {request.max_length} words."""

        response = self.llm_model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,
                max_output_tokens=request.max_length,
            ),
        )

        summary_content = response.text

        # Store summary
        summary = Summary(
            id=str(uuid4()),
            summary_type=SummaryType.CROSS_PAPER,
            document_ids=request.document_ids,
            content=summary_content,
            citations=[c.model_dump() for c in all_citations],
        )
        self.summary_repo.create(summary)

        return SummaryResponse(
            id=summary.id,
            summary_type=SummaryType.CROSS_PAPER,
            document_ids=request.document_ids,
            content=summary_content,
            citations=all_citations,
            created_at=summary.created_at,
        )

    def analyze_last_document(
        self,
        request: LastDocumentAnalysisRequest,
    ) -> SummaryResponse:
        """Analyze what's new in the last document compared to existing corpus."""
        # Get the new document
        new_doc = self.document_repo.get_by_id(request.document_id)
        if not new_doc:
            raise ValueError(f"Document {request.document_id} not found")

        # Get comparison document IDs
        compare_ids = request.compare_to_document_ids
        if not compare_ids:
            compare_ids = self.document_repo.get_all_ids(exclude_id=request.document_id)

        if not compare_ids:
            raise ValueError("No documents to compare against")

        # Get chunks from new document
        new_chunks = self.chunk_repo.get_all_for_document(request.document_id)
        if not new_chunks:
            raise ValueError("No chunks found in new document")

        # Find novel content by comparing embeddings
        novel_chunks = []
        citations = []

        for chunk in new_chunks:
            # Get embedding for this chunk
            chunk_embedding = self.embedding_service.embed_text(chunk.text)

            # Search for similar content in existing corpus
            results = self.vector_store.search_with_filters(
                query_embedding=chunk_embedding,
                document_ids=compare_ids,
                top_k=3,
            )

            # Check if this chunk is novel (low similarity to existing content)
            if results["distances"]:
                min_distance = min(results["distances"])
                similarity = 1 - min_distance
                if similarity < request.novelty_threshold:
                    novel_chunks.append((chunk, similarity))

        # Sort by novelty (lower similarity = more novel)
        novel_chunks.sort(key=lambda x: x[1])

        # Build context from novel chunks
        context_parts = []
        for chunk, similarity in novel_chunks[:15]:  # Top 15 most novel
            section = chunk.section_title or chunk.section_path or ""
            pages = f"p.{chunk.page_start + 1}-{chunk.page_end + 1}"
            context_parts.append(
                f"[{section}] ({pages}) - Novelty: {(1-similarity)*100:.1f}%:\n{chunk.text}"
            )
            citations.append(SummaryCitation(
                document_id=new_doc.id,
                document_title=new_doc.title,
                section_path=chunk.section_path,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
            ))

        if not context_parts:
            summary_content = "No significantly novel content was found in this document compared to the existing corpus."
        else:
            context = "\n\n".join(context_parts)
            doc_name = new_doc.title or new_doc.filename

            prompt = f"""Analyze what's new in the research document "{doc_name}" compared to existing literature.

Novel content from the document:
{context}

Provide an analysis covering:
1. Main novel contributions
2. New methodologies or approaches introduced
3. Unique findings not present in existing corpus
4. How this document advances the field
5. Potential impact of these novel contributions

Be specific about what makes each point novel."""

            response = self.llm_model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=2000,
                ),
            )

            summary_content = response.text

        # Store summary
        summary = Summary(
            id=str(uuid4()),
            summary_type=SummaryType.LAST_DOCUMENT,
            document_ids=[request.document_id] + compare_ids,
            content=summary_content,
            citations=[c.model_dump() for c in citations],
            query=f"Novelty threshold: {request.novelty_threshold}",
        )
        self.summary_repo.create(summary)

        return SummaryResponse(
            id=summary.id,
            summary_type=SummaryType.LAST_DOCUMENT,
            document_ids=[request.document_id],
            content=summary_content,
            citations=citations,
            created_at=summary.created_at,
        )
