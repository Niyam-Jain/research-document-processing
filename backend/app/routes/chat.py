"""Chat (RAG) API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.rag_service import RAGService
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
):
    """
    Chat with the research library using RAG.

    The system retrieves relevant chunks from the document corpus
    and uses them to generate an answer with citations.

    Supports filtering by:
    - document_ids: Restrict to specific documents
    - tags: Filter by document tags
    """
    rag_service = RAGService(db)
    return rag_service.chat(request)
