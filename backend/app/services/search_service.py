"""Semantic search service."""

from typing import Optional
from sqlalchemy.orm import Session

from app.repositories.chunk_repo import ChunkRepository
from app.repositories.document_repo import DocumentRepository
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.schemas.search import SearchRequest, SearchResponse, SearchResult, SearchFilters


class SearchService:
    """Service for semantic search."""

    def __init__(self, db: Session):
        self.db = db
        self.chunk_repo = ChunkRepository(db)
        self.document_repo = DocumentRepository(db)
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()

    def search(self, request: SearchRequest) -> SearchResponse:
        """
        Perform semantic search with filters.

        Args:
            request: Search request with query and filters

        Returns:
            Search response with results
        """
        # Generate query embedding
        query_text = request.query
        if request.topic_focus:
            query_text = f"{request.topic_focus}: {request.query}"

        query_embedding = self.embedding_service.embed_text(query_text)

        # Build filters for vector store
        document_ids = None
        tags = None
        year_from = None
        year_to = None

        if request.filters:
            document_ids = request.filters.document_ids
            tags = request.filters.tags
            year_from = request.filters.year_from
            year_to = request.filters.year_to

        # Search vector store
        results = self.vector_store.search_with_filters(
            query_embedding=query_embedding,
            document_ids=document_ids,
            tags=tags,
            year_from=year_from,
            year_to=year_to,
            top_k=request.top_k,
        )

        # Build response
        search_results = []
        chunk_ids = results["ids"]
        distances = results["distances"]
        metadatas = results["metadatas"]
        documents = results.get("documents", [])

        # Get chunks from database for additional info
        chunks = self.chunk_repo.get_by_ids(chunk_ids) if chunk_ids else []
        chunk_map = {chunk.id: chunk for chunk in chunks}

        # Get unique document IDs and fetch documents
        unique_doc_ids = list(set(m.get("document_id") for m in metadatas if m.get("document_id")))
        doc_map = {}
        for doc_id in unique_doc_ids:
            doc = self.document_repo.get_by_id(doc_id)
            if doc:
                doc_map[doc_id] = doc

        for i, chunk_id in enumerate(chunk_ids):
            metadata = metadatas[i] if i < len(metadatas) else {}
            chunk = chunk_map.get(chunk_id)
            doc = doc_map.get(metadata.get("document_id"))

            # Convert distance to similarity score (ChromaDB returns distances)
            score = 1 - distances[i] if i < len(distances) else 0

            result = SearchResult(
                chunk_id=chunk_id,
                document_id=metadata.get("document_id", ""),
                document_title=doc.title if doc else None,
                document_filename=doc.filename if doc else "",
                section_path=metadata.get("section_path"),
                section_title=metadata.get("section_title"),
                page_start=metadata.get("page_start", 0),
                page_end=metadata.get("page_end", 0),
                text=chunk.text if chunk and request.include_text else None,
                score=score,
                token_count=chunk.token_count if chunk else 0,
            )
            search_results.append(result)

        return SearchResponse(
            query=request.query,
            results=search_results,
            total_results=len(search_results),
            filters_applied=request.filters,
        )

    def search_within_document(
        self,
        query: str,
        document_id: str,
        top_k: int = 10,
    ) -> SearchResponse:
        """Search within a specific document."""
        request = SearchRequest(
            query=query,
            top_k=top_k,
            filters=SearchFilters(document_ids=[document_id]),
        )
        return self.search(request)
