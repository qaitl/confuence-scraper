"""Export routes - Markdown generation and file export."""

import asyncio
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from src.api.dependencies import get_confluence_client, get_tree_builder
from src.api.models import ExportProgressResponse
from src.config import settings
from src.core.confluence_client import ConfluenceClient
from src.core.markdown_exporter import MarkdownExporter
from src.core.tree_builder import TreeBuilder
from src.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/export", tags=["export"])

# Global export state (in-memory)
_export_state = {
    "status": "idle",  # idle, running, completed, failed
    "processed": 0,
    "total": 0,
    "current_page_id": None,
    "current_page_title": None,
    "errors": [],
    "exported_files": [],
}


def reset_export_state():
    """Reset export state."""
    global _export_state
    _export_state = {
        "status": "idle",
        "processed": 0,
        "total": 0,
        "current_page_id": None,
        "current_page_title": None,
        "errors": [],
        "exported_files": [],
    }


@router.post("/start")
async def start_export(
    confluence: ConfluenceClient = Depends(get_confluence_client),
    tree: TreeBuilder = Depends(get_tree_builder),
) -> ExportProgressResponse:
    """Start exporting selected pages to Markdown.

    Fetches full page content, converts to Markdown, and saves with metadata.
    """
    global _export_state

    reset_export_state()

    # Get checked pages
    checked_pages = tree.get_checked_nodes()
    if not checked_pages:
        raise HTTPException(status_code=400, detail="No pages selected for export")

    _export_state["status"] = "running"
    _export_state["total"] = len(checked_pages)

    logger.info(f"Starting export of {len(checked_pages)} pages")

    # Create exporter
    exporter = MarkdownExporter(export_dir=settings.export_dir)

    # Build title → link map: exported pages → local filename, others → Confluence URL
    base_url = settings.confluence_base_url.rstrip("/").replace("/api/v2", "")
    exported_titles = {p.title for p in checked_pages}
    page_title_map: dict[str, str] = {}
    for p in checked_pages:
        page_title_map[p.title] = exporter.filename_for(p.id, p.title)
    for node_id, node in tree.nodes.items():
        if node.title not in exported_titles:
            if node.confluence_url:
                page_title_map[node.title] = f"{base_url}{node.confluence_url}"
            else:
                page_title_map[node.title] = f"{base_url}/pages/{node_id}"

    # Export each page
    for idx, page_node in enumerate(checked_pages, 1):
        page_id = page_node.id
        _export_state["current_page_id"] = page_id
        _export_state["current_page_title"] = page_node.title
        _export_state["processed"] = idx

        try:
            logger.info(f"Exporting page {idx}/{len(checked_pages)}: {page_id}")

            # Fetch full page body
            body_html = await asyncio.wait_for(
                confluence.get_page_body(page_id),
                timeout=settings.export_timeout_seconds,
            )

            if not body_html:
                error_msg = f"Page {page_id}: No content found"
                _export_state["errors"].append(error_msg)
                logger.warning(error_msg)
                continue

            # Export to Markdown
            file_path = exporter.save_markdown(
                page_id=page_id,
                title=page_node.title,
                body=body_html,
                confluence_url=page_node.confluence_url or "",
                page_title_map=page_title_map,
            )

            if file_path:
                _export_state["exported_files"].append(str(file_path))
                logger.info(f"Exported: {file_path}")
            else:
                error_msg = f"Page {page_id}: Failed to save markdown"
                _export_state["errors"].append(error_msg)
                logger.error(error_msg)

        except asyncio.TimeoutError:
            error_msg = f"Page {page_id}: Timeout after {settings.export_timeout_seconds}s"
            _export_state["errors"].append(error_msg)
            logger.warning(error_msg)

        except Exception as e:
            error_msg = f"Page {page_id}: {str(e)}"
            _export_state["errors"].append(error_msg)
            logger.error(error_msg)

    # Final status
    if _export_state["exported_files"]:
        _export_state["status"] = "completed"
        logger.info(
            f"Export completed: {len(_export_state['exported_files'])} files, "
            f"{len(_export_state['errors'])} errors"
        )
    else:
        _export_state["status"] = "failed"
        logger.error("Export failed: No files exported")

    return ExportProgressResponse(**_export_state)


@router.get("/progress")
async def get_export_progress() -> ExportProgressResponse:
    """Get current export progress."""
    return ExportProgressResponse(**_export_state)


@router.get("/status")
async def get_export_status() -> dict:
    """Get export summary statistics."""
    return {
        "status": _export_state["status"],
        "processed": _export_state["processed"],
        "total": _export_state["total"],
        "exported": len(_export_state["exported_files"]),
        "errors": len(_export_state["errors"]),
        "export_dir": str(settings.export_dir),
    }
