"""Pydantic schemas for API request/response validation."""

from app.schemas.document import (
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    DocumentListResponse,
)
from app.schemas.chunk import ChunkResponse, ChunkListResponse
from app.schemas.job import JobResponse, JobListResponse
from app.schemas.search import SearchRequest, SearchResponse, SearchResult
from app.schemas.chat import ChatRequest, ChatResponse, Citation
from app.schemas.summary import (
    SummaryRequest,
    CrossPaperSummaryRequest,
    LastDocumentAnalysisRequest,
    SummaryResponse,
)

__all__ = [
    "DocumentCreate",
    "DocumentUpdate",
    "DocumentResponse",
    "DocumentListResponse",
    "ChunkResponse",
    "ChunkListResponse",
    "JobResponse",
    "JobListResponse",
    "SearchRequest",
    "SearchResponse",
    "SearchResult",
    "ChatRequest",
    "ChatResponse",
    "Citation",
    "SummaryRequest",
    "CrossPaperSummaryRequest",
    "LastDocumentAnalysisRequest",
    "SummaryResponse",
]
