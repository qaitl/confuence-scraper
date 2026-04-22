"""FastAPI dependency injection."""

from src.config import settings
from src.core.confluence_client import ConfluenceClient
from src.core.tree_builder import TreeBuilder


# Global services (initialized once)
_confluence_client: ConfluenceClient | None = None
_tree_builder: TreeBuilder | None = None


def get_confluence_client() -> ConfluenceClient:
    """Get or create Confluence client."""
    global _confluence_client
    if _confluence_client is None:
        _confluence_client = ConfluenceClient(
            email=settings.confluence_email,
            token=settings.confluence_token,
            base_url=settings.confluence_base_url,
        )
    return _confluence_client


def get_tree_builder() -> TreeBuilder:
    """Get or create tree builder."""
    global _tree_builder
    if _tree_builder is None:
        _tree_builder = TreeBuilder(max_children_limit=settings.max_children_limit)
    return _tree_builder
