"""RAG (Retrieval Augmented Generation) service."""

from typing import Optional
from uuid import uuid4
import google.generativeai as genai
from sqlalchemy.orm import Session

from app.config import settings
from app.repositories.chunk_repo import ChunkRepository
from app.repositories.document_repo import DocumentRepository
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.schemas.chat import ChatRequest, ChatResponse, Citation, ChatFilters


class RAGService:
    """Service for RAG-based question answering."""

    SYSTEM_PROMPT = """You are a research assistant that answers questions based on the provided context from research documents.

Instructions:
1. Answer the question based ONLY on the provided context
2. If the context doesn't contain enough information, say so clearly
3. Cite your sources using [1], [2], etc. format corresponding to the context chunks
4. Be precise and accurate in your answers
5. If multiple sources support a point, cite all of them

Context chunks are provided with metadata including document name, section, and page numbers."""

    def __init__(self, db: Session):
        self.db = db
        self.chunk_repo = ChunkRepository(db)
        self.document_repo = DocumentRepository(db)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        # Configure Gemini
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.llm_model = genai.GenerativeModel(
            model_name=settings.LLM_MODEL,
            system_instruction=self.SYSTEM_PROMPT,
        )

    def chat(self, request: ChatRequest) -> ChatResponse:
        """
        Process a chat message with RAG.

        Args:
            request: Chat request with message and filters

        Returns:
            Chat response with answer and citations
        """
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(request.message)

        # Build filters
        document_ids = None
        if request.filters and request.filters.document_ids:
            document_ids = request.filters.document_ids

        # Retrieve relevant chunks
        results = self.vector_store.search_with_filters(
            query_embedding=query_embedding,
            document_ids=document_ids,
            top_k=request.top_k,
        )

        # Get chunks from database
        chunk_ids = results["ids"]
        chunks = self.chunk_repo.get_by_ids(chunk_ids) if chunk_ids else []
        chunk_map = {chunk.id: chunk for chunk in chunks}

        # Get documents
        metadatas = results["metadatas"]
        unique_doc_ids = list(set(m.get("document_id") for m in metadatas if m.get("document_id")))
        doc_map = {}
        for doc_id in unique_doc_ids:
            doc = self.document_repo.get_by_id(doc_id)
            if doc:
                doc_map[doc_id] = doc

        # Build context for LLM
        context_parts = []
        citations = []

        for i, chunk_id in enumerate(chunk_ids):
            chunk = chunk_map.get(chunk_id)
            if not chunk:
                continue

            metadata = metadatas[i] if i < len(metadatas) else {}
            doc = doc_map.get(metadata.get("document_id"))
            distance = results["distances"][i] if i < len(results["distances"]) else 1

            # Build context entry
            doc_name = doc.title or doc.filename if doc else "Unknown"
            section = metadata.get("section_title") or metadata.get("section_path") or ""
            pages = f"p.{chunk.page_start + 1}"
            if chunk.page_end != chunk.page_start:
                pages = f"p.{chunk.page_start + 1}-{chunk.page_end + 1}"

            context_parts.append(
                f"[{i + 1}] {doc_name}"
                f"{f' - {section}' if section else ''}"
                f" ({pages}):\n{chunk.text}"
            )

            # Build citation
            citations.append(Citation(
                chunk_id=chunk_id,
                document_id=chunk.document_id,
                document_title=doc.title if doc else None,
                document_filename=doc.filename if doc else "",
                section_path=metadata.get("section_path"),
                section_title=metadata.get("section_title"),
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                text_preview=chunk.text[:300] + "..." if len(chunk.text) > 300 else chunk.text,
                relevance_score=1 - distance,
            ))

        # Call LLM
        context = "\n\n".join(context_parts)
        user_message = f"""Context:
{context}

Question: {request.message}

Answer the question based on the context above. Cite sources using [1], [2], etc."""

        response = self.llm_model.generate_content(
            user_message,
            generation_config=genai.types.GenerationConfig(
                temperature=settings.LLM_TEMPERATURE,
                max_output_tokens=settings.LLM_MAX_TOKENS,
            ),
        )

        answer = response.text

        # Generate conversation ID if not provided
        conversation_id = request.conversation_id or str(uuid4())

        return ChatResponse(
            message=answer,
            conversation_id=conversation_id,
            citations=citations,
            sources_used=len(citations),
        )
