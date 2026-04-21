"""UI routes - HTMX template rendering."""

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

from src.api.dependencies import get_confluence_client, get_tree_builder
from src.api.routes import export as export_routes
from src.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["ui"])

# Setup templates
templates_dir = Path(__file__).parent.parent.parent / "ui" / "templates"
templates = Jinja2Templates(directory=templates_dir)


@router.post("/api/pages/discover", response_class=HTMLResponse)
async def discover_pages_html(
    request: Request,
    page_ids: str = Form(...),
    confluence = Depends(get_confluence_client),
    tree = Depends(get_tree_builder),
) -> str:
    """Discover pages and return HTML tree (HTMX endpoint)."""

    # Parse page IDs from form data
    ids = [pid.strip() for pid in page_ids.split(",") if pid.strip()]

    for page_id in ids:
        try:
            page = await confluence.get_page(page_id)
            if page is None:
                logger.warning(f"Page {page_id} not found")
                continue

            title = page.get("title", f"Page {page_id}")
            confluence_url = page.get("_links", {}).get("webui", "")

            tree.add_node(
                node_id=page_id,
                title=title,
                node_type="page",
                parent_id=None,
                confluence_url=confluence_url,
            )
            logger.info(f"Discovered page: {page_id} ({title})")

        except Exception as e:
            logger.error(f"Error discovering page {page_id}: {e}")

    # Render tree
    state = tree.get_tree_state()
    return templates.TemplateResponse(
        "tree.html",
        {"request": request, "roots": state["roots"]},
    )


@router.get("/api/pages/tree", response_class=HTMLResponse)
async def get_tree_html(
    request: Request,
    tree = Depends(get_tree_builder),
) -> str:
    """Get tree state as HTML (HTMX endpoint)."""
    state = tree.get_tree_state()

    return templates.TemplateResponse(
        "tree.html",
        {"request": request, "roots": state["roots"]},
    )


@router.post("/api/pages/{page_id}/toggle", response_class=HTMLResponse)
async def toggle_page_html(
    request: Request,
    page_id: str,
    checked: bool = Form(...),
    tree = Depends(get_tree_builder),
) -> str:
    """Toggle page and return updated tree (HTMX endpoint)."""

    node = tree.toggle_node(page_id, checked)
    if node is None:
        return f'<p class="error">Page {page_id} not found</p>'

    logger.info(f"Toggled page {page_id}: checked={checked}")

    state = tree.get_tree_state()
    return templates.TemplateResponse(
        "tree.html",
        {"request": request, "roots": state["roots"]},
    )


@router.post("/api/pages/{page_id}/load-children", response_class=HTMLResponse)
async def load_children_html(
    request: Request,
    page_id: str,
    load_linked: bool = True,
    confluence = Depends(get_confluence_client),
    tree = Depends(get_tree_builder),
) -> str:
    """Load children and return updated tree (HTMX endpoint)."""

    if page_id not in tree.nodes:
        return f'<p class="error">Page {page_id} not found</p>'

    try:
        # Load children
        children_data = await confluence.get_direct_children(page_id)
        children_results = children_data.get("results", [])

        for child in children_results:
            child_id = child.get("id")
            child_title = child.get("title", f"Page {child_id}")
            confluence_url = child.get("_links", {}).get("webui", "") if "_links" in child else ""

            tree.add_node(
                node_id=child_id,
                title=child_title,
                node_type="page",
                parent_id=page_id,
                confluence_url=confluence_url,
            )

        tree.add_children(page_id, [c.get("id") for c in children_results])

        # Load linked pages
        if load_linked:
            try:
                linked_ids = await confluence.extract_linked_pages(page_id)
                for linked_id in linked_ids:
                    if linked_id == page_id:
                        continue

                    try:
                        linked_page = await confluence.get_page(linked_id)
                        if linked_page:
                            linked_title = linked_page.get("title", f"Page {linked_id}")
                            linked_url = linked_page.get("_links", {}).get("webui", "")

                            tree.add_node(
                                node_id=linked_id,
                                title=linked_title,
                                node_type="linked",
                                parent_id=page_id,
                                confluence_url=linked_url,
                            )
                    except Exception as e:
                        logger.warning(f"Failed to load linked page {linked_id}: {e}")

            except Exception as e:
                logger.warning(f"Failed to extract linked pages from {page_id}: {e}")

        tree.mark_children_loaded(page_id)
        logger.info(f"Finished loading children for {page_id}")

    except Exception as e:
        logger.error(f"Error loading children for {page_id}: {e}")
        return f'<p class="error">Error loading children: {str(e)}</p>'

    state = tree.get_tree_state()
    return templates.TemplateResponse(
        "tree.html",
        {"request": request, "roots": state["roots"]},
    )


@router.post("/api/export/start", response_class=HTMLResponse)
async def start_export_html(
    request: Request,
    confluence = Depends(get_confluence_client),
    tree = Depends(get_tree_builder),
) -> str:
    """Start export and return progress (HTMX endpoint)."""
    # Call the export service
    result = await export_routes.start_export(confluence, tree)

    # Render progress template
    return templates.TemplateResponse(
        "export_progress.html",
        {
            "request": request,
            "status": result.status,
            "processed": result.processed,
            "total": result.total,
            "current_page_title": result.current_page_title,
            "errors": result.errors,
            "exported_files": result.exported_files,
        },
    )


@router.get("/api/export/progress", response_class=HTMLResponse)
async def get_export_progress_html(request: Request) -> str:
    """Get export progress as HTML (HTMX endpoint)."""
    result = await export_routes.get_export_progress()

    return templates.TemplateResponse(
        "export_progress.html",
        {
            "request": request,
            "status": result.status,
            "processed": result.processed,
            "total": result.total,
            "current_page_title": result.current_page_title,
            "errors": result.errors,
            "exported_files": result.exported_files,
        },
    )
