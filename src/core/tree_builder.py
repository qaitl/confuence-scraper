"""Tree state management for page hierarchy."""

from dataclasses import dataclass, field
from typing import Optional

from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class TreeNode:
    """Represents a page in the tree hierarchy."""

    id: str
    title: str
    type: str  # "page" or "linked"
    checked: bool = False
    children_loaded: bool = False
    children: list[str] = field(default_factory=list)
    parent_id: Optional[str] = None
    confluence_url: Optional[str] = None
    excerpt: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "title": self.title,
            "type": self.type,
            "checked": self.checked,
            "children_loaded": self.children_loaded,
            "children": self.children,
            "parent_id": self.parent_id,
            "confluence_url": self.confluence_url,
            "excerpt": self.excerpt,
        }


class TreeBuilder:
    """Manages the tree state and operations."""

    def __init__(self, max_children_limit: int = 100):
        """Initialize TreeBuilder.

        Args:
            max_children_limit: Max children per page (safety limit)
        """
        self.max_children_limit = max_children_limit
        self.nodes: dict[str, TreeNode] = {}
        self.root_nodes: list[str] = []
        self.visited: set[str] = set()

    def add_node(
        self,
        node_id: str,
        title: str,
        node_type: str = "page",
        parent_id: Optional[str] = None,
        confluence_url: Optional[str] = None,
    ) -> TreeNode:
        """Add a node to the tree.

        Args:
            node_id: Page ID
            title: Page title
            node_type: "page" or "linked"
            parent_id: Parent page ID
            confluence_url: Full Confluence URL

        Returns:
            Created TreeNode
        """
        if node_id in self.nodes:
            return self.nodes[node_id]

        node = TreeNode(
            id=node_id,
            title=title,
            type=node_type,
            parent_id=parent_id,
            confluence_url=confluence_url,
        )
        self.nodes[node_id] = node

        if parent_id:
            if parent_id in self.nodes:
                if node_id not in self.nodes[parent_id].children:
                    self.nodes[parent_id].children.append(node_id)
        else:
            if node_id not in self.root_nodes:
                self.root_nodes.append(node_id)

        logger.info(f"Added node {node_id} ({title}) - parent: {parent_id}")
        return node

    def toggle_node(self, node_id: str, checked: bool) -> Optional[TreeNode]:
        """Toggle a node's checked state.

        Args:
            node_id: Page ID
            checked: New checked state

        Returns:
            Updated TreeNode or None if not found
        """
        if node_id not in self.nodes:
            logger.warning(f"Node {node_id} not found")
            return None

        self.nodes[node_id].checked = checked
        logger.info(f"Toggled node {node_id} - checked: {checked}")
        return self.nodes[node_id]

    def mark_children_loaded(self, node_id: str) -> None:
        """Mark children as loaded for a node.

        Args:
            node_id: Page ID
        """
        if node_id in self.nodes:
            self.nodes[node_id].children_loaded = True
            logger.info(f"Marked children loaded for {node_id}")

    def add_children(self, parent_id: str, child_ids: list[str]) -> None:
        """Add children to a parent node.

        Args:
            parent_id: Parent page ID
            child_ids: List of child page IDs
        """
        if parent_id not in self.nodes:
            logger.warning(f"Parent node {parent_id} not found")
            return

        # Enforce safety limit
        if len(child_ids) > self.max_children_limit:
            logger.warning(
                f"Parent {parent_id} has {len(child_ids)} children, "
                f"limiting to {self.max_children_limit}"
            )
            child_ids = child_ids[: self.max_children_limit]

        for child_id in child_ids:
            if child_id not in self.nodes[parent_id].children:
                self.nodes[parent_id].children.append(child_id)

        logger.info(f"Added {len(child_ids)} children to {parent_id}")

    def get_checked_nodes(self) -> list[TreeNode]:
        """Get all checked nodes.

        Returns:
            List of checked TreeNodes
        """
        return [node for node in self.nodes.values() if node.checked]

    def get_tree_state(self) -> dict:
        """Get current tree state as dict for JSON serialization.

        Returns:
            Tree state dict
        """
        def build_tree_dict(node_id: str, visited: set[str]) -> dict:
            if node_id in visited:
                return {"id": node_id, "title": "⚠️ Circular reference"}

            visited.add(node_id)
            node = self.nodes[node_id]
            children = [
                build_tree_dict(child_id, visited.copy())
                for child_id in node.children
                if child_id in self.nodes
            ]

            return {
                **node.to_dict(),
                "children": children,
            }

        root_tree = [
            build_tree_dict(root_id, set())
            for root_id in self.root_nodes
            if root_id in self.nodes
        ]

        return {
            "roots": root_tree,
            "total_nodes": len(self.nodes),
            "checked_count": len(self.get_checked_nodes()),
        }

    def detect_cycle(self, node_id: str) -> bool:
        """Detect if a node is part of a cycle.

        Args:
            node_id: Page ID to check

        Returns:
            True if cycle detected, False otherwise
        """
        visited = set()
        stack = [node_id]

        while stack:
            current = stack.pop()
            if current in visited:
                logger.warning(f"Cycle detected involving node {current}")
                return True

            visited.add(current)

            if current in self.nodes:
                for child_id in self.nodes[current].children:
                    if child_id == node_id:  # Cycle back to start
                        logger.warning(f"Cycle detected: {node_id} -> ... -> {node_id}")
                        return True
                    if child_id not in visited:
                        stack.append(child_id)

        return False
