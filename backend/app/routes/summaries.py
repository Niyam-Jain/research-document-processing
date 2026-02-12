"""Summary API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.summary_service import SummaryService
from app.repositories.summary_repo import SummaryRepository
from app.workers.tasks import (
    generate_document_summary_task,
    generate_cross_paper_summary_task,
    analyze_last_document_task,
)
from app.schemas.summary import (
    SummaryRequest,
    CrossPaperSummaryRequest,
    LastDocumentAnalysisRequest,
    SummaryResponse,
)

router = APIRouter(prefix="/summarize", tags=["summaries"])


@router.post("/document", response_model=SummaryResponse)
async def summarize_document(
    request: SummaryRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a summary for a single document.

    Optionally focus on specific topics.
    """
    try:
        summary_service = SummaryService(db)
        return summary_service.summarize_document(request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/document/async")
async def summarize_document_async(
    request: SummaryRequest,
    db: Session = Depends(get_db),
):
    """
    Queue document summary generation as background task.

    Returns task ID for progress tracking.
    """
    task = generate_document_summary_task.delay(
        document_id=request.document_id,
        focus_topics=request.focus_topics,
        max_length=request.max_length,
    )
    return {"task_id": task.id, "status": "queued"}


@router.post("/cross", response_model=SummaryResponse)
async def cross_paper_summary(
    request: CrossPaperSummaryRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a comparative summary across multiple papers.

    Compares and synthesizes findings from selected documents.
    """
    try:
        summary_service = SummaryService(db)
        return summary_service.cross_paper_summary(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/cross/async")
async def cross_paper_summary_async(
    request: CrossPaperSummaryRequest,
    db: Session = Depends(get_db),
):
    """
    Queue cross-paper summary generation as background task.
    """
    task = generate_cross_paper_summary_task.delay(
        document_ids=request.document_ids,
        comparison_aspects=request.comparison_aspects,
        max_length=request.max_length,
    )
    return {"task_id": task.id, "status": "queued"}


@router.post("/analyze/last-document", response_model=SummaryResponse)
async def analyze_last_document(
    request: LastDocumentAnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze what's new in the latest document compared to existing corpus.

    Identifies novel contributions, methodologies, and findings.
    """
    try:
        summary_service = SummaryService(db)
        return summary_service.analyze_last_document(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/analyze/last-document/async")
async def analyze_last_document_async(
    request: LastDocumentAnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Queue last-document analysis as background task.
    """
    task = analyze_last_document_task.delay(
        document_id=request.document_id,
        compare_to_document_ids=request.compare_to_document_ids,
        novelty_threshold=request.novelty_threshold,
    )
    return {"task_id": task.id, "status": "queued"}


@router.get("/{summary_id}", response_model=SummaryResponse)
async def get_summary(
    summary_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific summary by ID."""
    summary_repo = SummaryRepository(db)
    summary = summary_repo.get_by_id(summary_id)

    if not summary:
        raise HTTPException(status_code=404, detail="Summary not found")

    from app.schemas.summary import SummaryCitation
    citations = [SummaryCitation(**c) for c in summary.citations] if summary.citations else []

    return SummaryResponse(
        id=summary.id,
        summary_type=summary.summary_type,
        document_ids=summary.document_ids,
        content=summary.content,
        citations=citations,
        created_at=summary.created_at,
    )


@router.get("")
async def list_summaries(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all summaries."""
    summary_repo = SummaryRepository(db)
    summaries = summary_repo.get_all(limit=limit)

    return {
        "summaries": [
            {
                "id": s.id,
                "summary_type": s.summary_type.value,
                "document_ids": s.document_ids,
                "created_at": s.created_at.isoformat(),
            }
            for s in summaries
        ],
        "total": len(summaries),
    }
