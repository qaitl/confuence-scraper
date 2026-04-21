"""Pages API routes - Phase 2 implementation."""

from fastapi import APIRouter, HTTPException

from src.api.models import (
    ErrorResponse,
    LoadChildrenRequest,
    PageDiscoverRequest,
    PageToggleRequest,
    TreeNodeResponse,
    TreeStateResponse,
)
from src.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/pages", tags=["pages"])


@router.post("/discover", response_model=TreeStateResponse)
async def discover_pages(request: PageDiscoverRequest) -> TreeStateResponse:
    """Discover and add pages to tree.

    TODO: Phase 2 - Implement with ConfluenceClient and TreeBuilder
    """
    raise HTTPException(status_code=501, detail="Not implemented - Phase 2")


@router.get("/tree", response_model=TreeStateResponse)
async def get_tree() -> TreeStateResponse:
    """Get current tree state.

    TODO: Phase 2 - Implement with TreeBuilder
    """
    raise HTTPException(status_code=501, detail="Not implemented - Phase 2")


@router.post("/{page_id}/toggle", response_model=TreeNodeResponse)
async def toggle_page(page_id: str, request: PageToggleRequest) -> TreeNodeResponse:
    """Toggle page check state.

    TODO: Phase 2 - Implement with TreeBuilder
    """
    raise HTTPException(status_code=501, detail="Not implemented - Phase 2")


@router.post("/{page_id}/load-children", response_model=TreeStateResponse)
async def load_children(page_id: str, request: LoadChildrenRequest) -> TreeStateResponse:
    """Load children for a page (AJAX endpoint for HTMX).

    TODO: Phase 2 - Implement with ConfluenceClient and TreeBuilder
    """
    raise HTTPException(status_code=501, detail="Not implemented - Phase 2")
