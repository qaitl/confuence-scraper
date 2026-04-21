"""Markdown export from Confluence HTML."""

import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.config import settings
from src.logger import get_logger

logger = get_logger(__name__)


class MarkdownExporter:
    """Converts Confluence HTML to Markdown with metadata."""

    def __init__(self, export_dir: Optional[Path] = None):
        """Initialize MarkdownExporter.

        Args:
            export_dir: Directory for exports (default from settings)
        """
        self.export_dir = export_dir or settings.export_dir
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def html_to_markdown(self, html: str) -> str:
        """Convert HTML to Markdown using pandoc or fallback.

        Args:
            html: HTML content

        Returns:
            Markdown content
        """
        try:
            import pypandoc

            # Try pandoc conversion
            md = pypandoc.convert_text(
                html,
                "markdown",
                format="html",
                extra_args=[
                    "--wrap=none",
                    "--from=html",
                    "--to=markdown",
                    "--no-highlight",
                ],
            )

            if md and md.strip():
                logger.debug(f"Converted HTML to Markdown using pandoc")
                return md

        except ImportError:
            logger.debug("pypandoc not installed, using fallback")
        except Exception as e:
            logger.warning(f"Pandoc conversion failed: {e}, using fallback")

        # Fallback to basic conversion
        return self._basic_html_to_markdown(html)

    def _basic_html_to_markdown(self, html: str) -> str:
        """Basic HTML to Markdown conversion fallback.

        Args:
            html: HTML content

        Returns:
            Basic Markdown content
        """
        md = html

        # Headers
        md = re.sub(r'<h1[^>]*>(.*?)</h1>', r'# \1', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<h2[^>]*>(.*?)</h2>', r'## \1', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<h3[^>]*>(.*?)</h3>', r'### \1', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<h4[^>]*>(.*?)</h4>', r'#### \1', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<h5[^>]*>(.*?)</h5>', r'##### \1', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<h6[^>]*>(.*?)</h6>', r'###### \1', md, flags=re.IGNORECASE | re.DOTALL)

        # Formatting
        md = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<b[^>]*>(.*?)</b>', r'**\1**', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<i[^>]*>(.*?)</i>', r'*\1*', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<code[^>]*>(.*?)</code>', r'`\1`', md, flags=re.IGNORECASE | re.DOTALL)

        # Code blocks
        md = re.sub(
            r'<pre[^>]*>(.*?)</pre>',
            r'```\n\1\n```',
            md,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Lists
        md = re.sub(r'<li[^>]*>(.*?)</li>', r'- \1', md, flags=re.IGNORECASE | re.DOTALL)

        # Links
        md = re.sub(
            r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>(.*?)</a>',
            r'[\2](\1)',
            md,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Images
        md = re.sub(
            r'<img[^>]*src=["\']([^"\']*)["\'][^>]*alt=["\']([^"\']*)["\'][^>]*>',
            r'![\2](\1)',
            md,
            flags=re.IGNORECASE,
        )
        md = re.sub(
            r'<img[^>]*alt=["\']([^"\']*)["\'][^>]*src=["\']([^"\']*)["\'][^>]*>',
            r'![\1](\2)',
            md,
            flags=re.IGNORECASE,
        )

        # Paragraphs
        md = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<div[^>]*>(.*?)</div>', r'\1\n', md, flags=re.IGNORECASE | re.DOTALL)

        # Line breaks
        md = re.sub(r'<br\s*/?>', '\n', md, flags=re.IGNORECASE)

        # Remove any remaining HTML tags
        md = re.sub(r'<[^>]+>', '', md)

        # Clean up whitespace
        md = re.sub(r'\n\n+', '\n\n', md)  # Multiple newlines → double
        md = re.sub(r'[ \t]+\n', '\n', md)  # Trailing whitespace

        return md.strip()

    def sanitize_filename(self, title: str) -> str:
        """Sanitize page title for filename.

        Args:
            title: Page title

        Returns:
            Safe filename
        """
        # Replace unsafe characters with underscore
        unsafe_chars = r'[/\\:*?"<>|]'
        safe = re.sub(unsafe_chars, '_', title)
        # Remove leading/trailing underscores and dots
        safe = safe.strip('_.')
        # Limit to reasonable length
        if len(safe) > 200:
            safe = safe[:200]
        return safe

    def save_markdown(
        self,
        page_id: str,
        title: str,
        body: str,
        confluence_url: str,
    ) -> Optional[Path]:
        """Save page as Markdown file with YAML frontmatter.

        Args:
            page_id: Confluence page ID
            title: Page title
            body: HTML body content
            confluence_url: Full Confluence page URL

        Returns:
            Path to saved file or None if error
        """
        try:
            # Convert HTML to Markdown
            markdown_body = self.html_to_markdown(body)

            # Create YAML frontmatter
            extracted_date = datetime.now().isoformat()
            safe_title = self.sanitize_filename(title)
            filename = f"{page_id}_{safe_title}.md"

            # Escape quotes in YAML values
            safe_title_yaml = title.replace('"', '\\"')
            safe_url = confluence_url.replace('"', '\\"')

            frontmatter = f"""---
confluence_id: "{page_id}"
confluence_url: "{safe_url}"
title: "{safe_title_yaml}"
extracted_date: "{extracted_date}"
extracted_by: "confluence-poc"
---

"""

            # Write file
            file_path = self.export_dir / filename
            content = frontmatter + markdown_body

            file_path.write_text(content, encoding="utf-8")
            logger.info(f"Exported page {page_id} ({len(content)} bytes) to {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error exporting page {page_id}: {e}")
            return None
