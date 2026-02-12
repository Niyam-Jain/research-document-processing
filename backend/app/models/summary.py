"""Summary model."""

import enum
from datetime import datetime
from uuid import uuid4

from sqlalchemy import String, DateTime, Enum, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SummaryType(str, enum.Enum):
    """Summary type."""
    DOCUMENT = "document"
    CROSS_PAPER = "cross_paper"
    LAST_DOCUMENT = "last_document"


class Summary(Base):
    """Summary model for storing generated summaries."""

    __tablename__ = "summaries"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    summary_type: Mapped[SummaryType] = mapped_column(
        Enum(SummaryType), nullable=False
    )
    document_ids: Mapped[list] = mapped_column(
        JSON, nullable=False
    )  # List of document IDs
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )  # Citation details
    query: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )  # Optional query/topic that triggered the summary
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    def __repr__(self) -> str:
        return f"<Summary(id={self.id}, type={self.summary_type})>"
