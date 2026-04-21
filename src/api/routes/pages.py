"""Pages API routes."""

from fastapi import APIRouter, Depends, HTTPException

from src.api.dependencies import get_confluence_client, get_tree_builder
from src.api.models import (
    ErrorResponse,
    LoadChildrenRequest,
    PageDiscoverRequest,
    PageToggleRequest,
    TreeNodeResponse,
    TreeStateResponse,
)
from src.core.confluence_client import ConfluenceClient
from src.core.tree_builder import TreeBuilder
from src.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/pages", tags=["pages"])


@router.post("/discover", response_model=TreeStateResponse)
async def discover_pages(
    request: PageDiscoverRequest,
    confluence: ConfluenceClient = Depends(get_confluence_client),
    tree: TreeBuilder = Depends(get_tree_builder),
) -> TreeStateResponse:
    """Discover and add pages to tree.

    Fetches metadata for given page IDs and adds them as root nodes.
    """
    errors = []
    added_count = 0

    for page_id in request.page_ids:
        try:
            page = await confluence.get_page(page_id)
            if page is None:
                errors.append(f"Page {page_id} not found")
                logger.warning(f"Page {page_id} not found")
                continue

            # Extract data from Confluence API response
            title = page.get("title", f"Page {page_id}")
            confluence_url = page.get("_links", {}).get("webui", "")

            # Add to tree
            tree.add_node(
                node_id=page_id,
                title=title,
                node_type="page",
                parent_id=None,
                confluence_url=confluence_url,
            )
            added_count += 1
            logger.info(f"Discovered page: {page_id} ({title})")

        except Exception as e:
            error_msg = f"Error discovering page {page_id}: {str(e)}"
            errors.append(error_msg)
            logger.error(error_msg)

    if not added_count and errors:
        logger.error(f"Failed to discover any pages: {errors}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to discover pages. Errors: {errors}",
        )

    state = tree.get_tree_state()
    if errors:
        logger.warning(f"Discovered {added_count} pages with {len(errors)} errors")

    return TreeStateResponse(**state)


@router.get("/tree", response_model=TreeStateResponse)
async def get_tree(
    tree: TreeBuilder = Depends(get_tree_builder),
) -> TreeStateResponse:
    """Get current tree state."""
    state = tree.get_tree_state()
    return TreeStateResponse(**state)


@router.post("/{page_id}/toggle", response_model=TreeNodeResponse)
async def toggle_page(
    page_id: str,
    request: PageToggleRequest,
    tree: TreeBuilder = Depends(get_tree_builder),
) -> TreeNodeResponse:
    """Toggle page check state.

    Checking a page will automatically load its children on next call to
    load-children endpoint.
    """
    node = tree.toggle_node(page_id, request.checked)
    if node is None:
        raise HTTPException(
            status_code=404,
            detail=f"Page {page_id} not found in tree",
        )

    logger.info(f"Toggled page {page_id}: checked={request.checked}")
    return TreeNodeResponse(**node.to_dict())


@router.post("/{page_id}/load-children", response_model=TreeStateResponse)
async def load_children(
    page_id: str,
    request: LoadChildrenRequest = LoadChildrenRequest(),
    confluence: ConfluenceClient = Depends(get_confluence_client),
    tree: TreeBuilder = Depends(get_tree_builder),
) -> TreeStateResponse:
    """Load children and linked pages for a page.

    This is an AJAX endpoint for HTMX progressive loading.
    Only loads children if not already loaded.
    """
    if page_id not in tree.nodes:
        raise HTTPException(
            status_code=404,
            detail=f"Page {page_id} not found in tree",
        )

    node = tree.nodes[page_id]
    if node.children_loaded:
        logger.info(f"Children already loaded for {page_id}")
        state = tree.get_tree_state()
        return TreeStateResponse(**state)

    try:
        # Load direct children
        children_data = await confluence.get_direct_children(page_id)
        children_results = children_data.get("results", [])

        logger.info(f"Found {len(children_results)} direct children for {page_id}")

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

        # Load linked pages if requested
        if request.load_linked:
            try:
                linked_ids = await confluence.extract_linked_pages(page_id)
                logger.info(f"Found {len(linked_ids)} linked pages for {page_id}")

                # Fetch metadata for linked pages
                for linked_id in linked_ids:
                    if linked_id == page_id:
                        continue  # Skip self-reference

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
        error_msg = f"Error loading children for {page_id}: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(
            status_code=500,
            detail=error_msg,
        )

    state = tree.get_tree_state()
    return TreeStateResponse(**state)
