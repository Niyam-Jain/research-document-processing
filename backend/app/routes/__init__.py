"""API route modules."""

from app.routes.documents import router as documents_router
from app.routes.jobs import router as jobs_router
from app.routes.search import router as search_router
from app.routes.chat import router as chat_router
from app.routes.summaries import router as summaries_router

__all__ = [
    "documents_router",
    "jobs_router",
    "search_router",
    "chat_router",
    "summaries_router",
]
