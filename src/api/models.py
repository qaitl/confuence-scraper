"""Pydantic models for API requests and responses."""

from typing import Optional

from pydantic import BaseModel, Field


class PageDiscoverRequest(BaseModel):
    """Request to discover and add pages to tree."""

    page_ids: list[str] = Field(..., description="List of Confluence page IDs")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {"page_ids": ["123456", "789012"]}
        }


class TreeNodeResponse(BaseModel):
    """Tree node response."""

    id: str
    title: str
    type: str  # "page" or "linked"
    checked: bool
    children_loaded: bool
    children: list[str]
    parent_id: Optional[str] = None
    confluence_url: Optional[str] = None
    excerpt: Optional[str] = None

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "id": "123456",
                "title": "Dashboard",
                "type": "page",
                "checked": False,
                "children_loaded": False,
                "children": [],
                "parent_id": None,
                "confluence_url": "https://workspace.atlassian.net/wiki/spaces/SPACE/pages/123456",
            }
        }


class TreeStateResponse(BaseModel):
    """Tree state response."""

    roots: list[dict]
    total_nodes: int
    checked_count: int

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "roots": [],
                "total_nodes": 0,
                "checked_count": 0,
            }
        }


class PageToggleRequest(BaseModel):
    """Request to toggle page check state."""

    checked: bool = Field(..., description="New checked state")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {"checked": True}
        }


class LoadChildrenRequest(BaseModel):
    """Request to load children for a page."""

    load_linked: bool = Field(default=True, description="Also load linked pages")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {"load_linked": True}
        }


class ExportRequest(BaseModel):
    """Request to export selected pages."""

    page_ids: Optional[list[str]] = Field(
        default=None, description="Specific page IDs to export (default: all checked)"
    )

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {"page_ids": None}
        }


class ExportProgressResponse(BaseModel):
    """Export progress response."""

    status: str  # "running", "completed", "failed", "paused"
    processed: int
    total: int
    current_page_id: Optional[str] = None
    current_page_title: Optional[str] = None
    errors: list[str] = Field(default_factory=list)
    exported_files: list[str] = Field(default_factory=list)

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "status": "running",
                "processed": 2,
                "total": 10,
                "current_page_id": "123456",
                "current_page_title": "Dashboard",
                "errors": [],
                "exported_files": [],
            }
        }


class ErrorResponse(BaseModel):
    """Error response."""

    error: str
    detail: Optional[str] = None

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "error": "Invalid page ID",
                "detail": "Page 999999 not found",
            }
        }
