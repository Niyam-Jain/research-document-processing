"""Search API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.search_service import SearchService
from app.schemas.search import SearchRequest, SearchResponse

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def semantic_search(
    request: SearchRequest,
    db: Session = Depends(get_db),
):
    """
    Perform semantic search across documents.

    Supports filtering by:
    - document_ids: Search within specific documents
    - tags: Filter by document tags
    - year_from/year_to: Filter by publication year range
    - topic_focus: Optional topic to guide retrieval
    """
    search_service = SearchService(db)
    return search_service.search(request)
