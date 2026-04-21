"""Export API routes - Phase 4 implementation."""

from fastapi import APIRouter, HTTPException

from src.api.models import ExportProgressResponse, ExportRequest
from src.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/export", tags=["export"])


@router.post("/start", response_model=ExportProgressResponse)
async def start_export(request: ExportRequest) -> ExportProgressResponse:
    """Start exporting selected pages to Markdown.

    TODO: Phase 4 - Implement with MarkdownExporter
    """
    raise HTTPException(status_code=501, detail="Not implemented - Phase 4")


@router.get("/progress", response_model=ExportProgressResponse)
async def get_export_progress() -> ExportProgressResponse:
    """Get export progress.

    TODO: Phase 4 - Implement progress tracking
    """
    raise HTTPException(status_code=501, detail="Not implemented - Phase 4")
