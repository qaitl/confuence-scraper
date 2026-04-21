"""Confluence Cloud API client wrapper."""

from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.logger import get_logger

logger = get_logger(__name__)


class ConfluenceClient:
    """Client for Confluence Cloud REST API v2."""

    def __init__(self, token: str, base_url: str):
        """Initialize Confluence API client.

        Args:
            token: Confluence API token
            base_url: Base URL for Confluence Cloud API v2
        """
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    @retry(
        stop=stop_after_attempt(settings.retry_max_attempts),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def get_page(self, page_id: str) -> Optional[dict]:
        """Fetch page metadata by ID.

        Args:
            page_id: Confluence page ID

        Returns:
            Page metadata dict or None if not found
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.base_url}/pages/{page_id}"
                response = await client.get(url, headers=self.headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.warning(f"Page {page_id} not found")
                return None
            logger.error(f"Error fetching page {page_id}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching page {page_id}: {e}")
            raise

    @retry(
        stop=stop_after_attempt(settings.retry_max_attempts),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def get_direct_children(
        self,
        page_id: str,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> dict:
        """Fetch direct child pages.

        Args:
            page_id: Parent page ID
            limit: Results limit (default from settings)
            cursor: Pagination cursor

        Returns:
            Response dict with results and pagination info
        """
        limit = limit or settings.pagination_limit
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.base_url}/pages/{page_id}/direct-children"
                params = {"limit": limit}
                if cursor:
                    params["cursor"] = cursor

                response = await client.get(url, headers=self.headers, params=params)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Error fetching children for page {page_id}: {e}")
            raise

    @retry(
        stop=stop_after_attempt(settings.retry_max_attempts),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def get_page_body(self, page_id: str, body_format: str = "storage") -> Optional[str]:
        """Fetch page body content.

        Args:
            page_id: Confluence page ID
            body_format: Body format ('storage' or 'view', default 'storage')

        Returns:
            Page body HTML or None if not found
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.base_url}/pages/{page_id}/body"
                params = {"version": "latest"}

                response = await client.get(url, headers=self.headers, params=params)
                response.raise_for_status()
                data = response.json()

                # Extract body from response
                if "body" in data and body_format in data["body"]:
                    return data["body"][body_format].get("value")
                return None
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.warning(f"Page body {page_id} not found")
                return None
            logger.error(f"Error fetching page body {page_id}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching page body {page_id}: {e}")
            raise

    def _extract_confluence_links(self, html: str) -> list[str]:
        """Extract Confluence page links from HTML body.

        Args:
            html: Page HTML content

        Returns:
            List of linked page IDs
        """
        import re

        # Pattern for Confluence internal links
        # Looking for patterns like /pages/123456/... or /wiki/spaces/SPACE/pages/123456
        pattern = r'/pages/(\d+)'
        matches = re.findall(pattern, html)
        return list(set(matches))  # Remove duplicates

    async def extract_linked_pages(self, page_id: str) -> list[str]:
        """Extract linked page IDs from page content.

        Args:
            page_id: Confluence page ID

        Returns:
            List of linked page IDs
        """
        body = await self.get_page_body(page_id)
        if not body:
            return []

        linked_ids = self._extract_confluence_links(body)
        logger.info(f"Found {len(linked_ids)} linked pages in page {page_id}")
        return linked_ids
