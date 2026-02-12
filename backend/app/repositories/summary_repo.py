"""Summary repository for data access."""

from typing import Optional
from sqlalchemy.orm import Session

from app.models.summary import Summary, SummaryType


class SummaryRepository:
    """Repository for summary operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, summary: Summary) -> Summary:
        """Create a new summary."""
        self.db.add(summary)
        self.db.commit()
        self.db.refresh(summary)
        return summary

    def get_by_id(self, summary_id: str) -> Optional[Summary]:
        """Get summary by ID."""
        return self.db.query(Summary).filter(Summary.id == summary_id).first()

    def get_by_document(
        self,
        document_id: str,
        summary_type: Optional[SummaryType] = None,
    ) -> list[Summary]:
        """Get summaries for a document."""
        query = self.db.query(Summary).filter(
            Summary.document_ids.contains([document_id])
        )
        if summary_type:
            query = query.filter(Summary.summary_type == summary_type)
        return query.order_by(Summary.created_at.desc()).all()

    def get_by_type(
        self,
        summary_type: SummaryType,
        limit: int = 50,
    ) -> list[Summary]:
        """Get summaries by type."""
        return (
            self.db.query(Summary)
            .filter(Summary.summary_type == summary_type)
            .order_by(Summary.created_at.desc())
            .limit(limit)
            .all()
        )

    def get_all(self, limit: int = 100) -> list[Summary]:
        """Get all summaries."""
        return (
            self.db.query(Summary)
            .order_by(Summary.created_at.desc())
            .limit(limit)
            .all()
        )

    def delete(self, summary_id: str) -> bool:
        """Delete a summary."""
        summary = self.get_by_id(summary_id)
        if summary:
            self.db.delete(summary)
            self.db.commit()
            return True
        return False
