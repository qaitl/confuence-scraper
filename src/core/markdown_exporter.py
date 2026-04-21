"""Markdown export from Confluence HTML."""

import re
import subprocess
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
        """Convert HTML to Markdown using pandoc.

        Args:
            html: HTML content

        Returns:
            Markdown content
        """
        try:
            import pypandoc

            # Convert HTML to Markdown
            md = pypandoc.convert_text(
                html,
                "markdown",
                format="html",
                extra_args=["--from=html", "--to=markdown", "--wrap=none"],
            )
            return md
        except ImportError:
            logger.error("pypandoc not installed, falling back to basic conversion")
            return self._basic_html_to_markdown(html)
        except Exception as e:
            logger.error(f"Error converting HTML to Markdown: {e}")
            return f"<!-- Failed to convert HTML: {e} -->\n\n{html}"

    def _basic_html_to_markdown(self, html: str) -> str:
        """Basic HTML to Markdown conversion fallback.

        Args:
            html: HTML content

        Returns:
            Basic Markdown content
        """
        # This is a simplified fallback - should use pandoc in production
        md = html
        md = re.sub(r'<h1[^>]*>(.*?)</h1>', r'# \1', md, flags=re.IGNORECASE)
        md = re.sub(r'<h2[^>]*>(.*?)</h2>', r'## \1', md, flags=re.IGNORECASE)
        md = re.sub(r'<h3[^>]*>(.*?)</h3>', r'### \1', md, flags=re.IGNORECASE)
        md = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', md, flags=re.IGNORECASE)
        md = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', md, flags=re.IGNORECASE)
        md = re.sub(r'<code[^>]*>(.*?)</code>', r'`\1`', md, flags=re.IGNORECASE)
        md = re.sub(r'<[^>]+>', '', md)  # Remove remaining HTML tags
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
        return re.sub(unsafe_chars, '_', title).strip('_')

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

            frontmatter = f"""---
confluence_id: "{page_id}"
confluence_url: "{confluence_url}"
title: "{title}"
extracted_date: "{extracted_date}"
extracted_by: "confluence-poc"
---

"""

            # Write file
            file_path = self.export_dir / filename
            content = frontmatter + markdown_body

            file_path.write_text(content, encoding="utf-8")
            logger.info(f"Exported page {page_id} to {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error exporting page {page_id}: {e}")
            return None
