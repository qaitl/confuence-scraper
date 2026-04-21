"""Export API routes - Phase 4 implementation."""

from fastapi import APIRouter, HTTPException

from src.api.models import ExportProgressResponse, ExportRequest
from src.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/export", tags=["export"])

# Placeholder for export state (Phase 4)
_export_state: dict = {}


@router.post("/start", response_model=ExportProgressResponse)
async def start_export(request: ExportRequest) -> ExportProgressResponse:
    """Start exporting selected pages to Markdown.

    Phase 4: Will implement with MarkdownExporter
    """
    # TODO: Phase 4 implementation
    raise HTTPException(
        status_code=501,
        detail="Export not implemented yet (Phase 4)",
    )


@router.get("/progress", response_model=ExportProgressResponse)
async def get_export_progress() -> ExportProgressResponse:
    """Get export progress.

    Phase 4: Will implement progress tracking
    """
    # TODO: Phase 4 implementation
    raise HTTPException(
        status_code=501,
        detail="Export not implemented yet (Phase 4)",
    )
