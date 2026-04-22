"""Markdown export from Confluence HTML."""

import html as html_module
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
        self.export_dir = export_dir or settings.export_dir
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def html_to_markdown(self, html: str, page_title_map: dict[str, str] | None = None) -> str:
        # Pre-process Confluence-specific macros before any conversion
        html = self._convert_code_macros(html)
        html = self._convert_ac_links(html, page_title_map or {})

        try:
            import pypandoc
            md = pypandoc.convert_text(
                html, "markdown", format="html",
                extra_args=["--wrap=none", "--no-highlight"],
            )
            if md and md.strip():
                return html_module.unescape(md)
        except (ImportError, Exception):
            pass

        return self._basic_html_to_markdown(html)

    # ------------------------------------------------------------------
    # Confluence macro converters (run before HTML→MD conversion)
    # ------------------------------------------------------------------

    def _convert_code_macros(self, html: str) -> str:
        """Replace <ac:structured-macro ac:name="code"> with fenced code blocks."""
        def replace(m: re.Match) -> str:
            body = m.group(0)
            lang_m = re.search(r'<ac:parameter ac:name="language">(.*?)</ac:parameter>', body, re.DOTALL)
            lang = html_module.unescape(lang_m.group(1).strip()) if lang_m else ""
            code_m = re.search(r'<!\[CDATA\[(.*?)]]>', body, re.DOTALL)
            code = code_m.group(1).strip() if code_m else ""
            return f"\n```{lang}\n{code}\n```\n"

        return re.sub(
            r'<ac:structured-macro[^>]*ac:name="code"[^>]*>.*?</ac:structured-macro>',
            replace, html, flags=re.DOTALL | re.IGNORECASE,
        )

    def _convert_ac_links(self, html: str, page_title_map: dict[str, str]) -> str:
        """Replace <ac:link> internal page links with Markdown links."""
        def replace(m: re.Match) -> str:
            body = m.group(0)

            # Extract page title from <ri:page ri:content-title="...">
            title_m = re.search(r'ri:content-title="([^"]*)"', body)
            if not title_m:
                # Not a page link (could be attachment etc.) — strip tags, keep text
                return re.sub(r'<[^>]+>', '', body)
            title = html_module.unescape(title_m.group(1))

            # Extract link display text
            text_m = re.search(r'<ac:link-body>(.*?)</ac:link-body>', body, re.DOTALL)
            if not text_m:
                text_m = re.search(r'<ac:plain-text-link-body>(.*?)</ac:plain-text-link-body>', body, re.DOTALL)
            text = html_module.unescape(re.sub(r'<[^>]+>', '', text_m.group(1))) if text_m else title

            target = page_title_map.get(title)
            if target:
                return f"[{text}]({target})"
            return text  # page not exported/discovered — render as plain text

        return re.sub(
            r'<ac:link[^>]*>.*?</ac:link>',
            replace, html, flags=re.DOTALL | re.IGNORECASE,
        )

    # ------------------------------------------------------------------
    # Basic HTML → Markdown fallback
    # ------------------------------------------------------------------

    def _basic_html_to_markdown(self, html: str) -> str:
        md = html

        # Headers
        for level in range(1, 7):
            h = '#' * level
            md = re.sub(rf'<h{level}[^>]*>(.*?)</h{level}>', rf'{h} \1', md, flags=re.IGNORECASE | re.DOTALL)

        # Inline formatting
        md = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<b[^>]*>(.*?)</b>', r'**\1**', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<i[^>]*>(.*?)</i>', r'*\1*', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<code[^>]*>(.*?)</code>', r'`\1`', md, flags=re.IGNORECASE | re.DOTALL)

        # Pre/code blocks (any remaining <pre> after macro conversion)
        md = re.sub(r'<pre[^>]*>(.*?)</pre>', r'```\n\1\n```', md, flags=re.IGNORECASE | re.DOTALL)

        # Lists
        md = re.sub(r'<li[^>]*>(.*?)</li>', r'- \1', md, flags=re.IGNORECASE | re.DOTALL)

        # Links (standard HTML)
        md = re.sub(
            r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>(.*?)</a>',
            r'[\2](\1)', md, flags=re.IGNORECASE | re.DOTALL,
        )

        # Images
        md = re.sub(
            r'<img[^>]*src=["\']([^"\']*)["\'][^>]*alt=["\']([^"\']*)["\'][^>]*>',
            r'![\2](\1)', md, flags=re.IGNORECASE,
        )
        md = re.sub(
            r'<img[^>]*alt=["\']([^"\']*)["\'][^>]*src=["\']([^"\']*)["\'][^>]*>',
            r'![\1](\2)', md, flags=re.IGNORECASE,
        )

        # Block elements
        md = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<div[^>]*>(.*?)</div>', r'\1\n', md, flags=re.IGNORECASE | re.DOTALL)
        md = re.sub(r'<br\s*/?>', '\n', md, flags=re.IGNORECASE)

        # Strip remaining tags
        md = re.sub(r'<[^>]+>', '', md)

        # Decode HTML entities (accents etc.)
        md = html_module.unescape(md)

        # Normalise whitespace
        md = re.sub(r'\n\n+', '\n\n', md)
        md = re.sub(r'[ \t]+\n', '\n', md)

        return md.strip()

    # ------------------------------------------------------------------
    # Filename helpers
    # ------------------------------------------------------------------

    def sanitize_filename(self, title: str) -> str:
        safe = re.sub(r'[/\\:*?"<>|]', '_', title).strip('_.')
        return safe[:200] if len(safe) > 200 else safe

    def filename_for(self, page_id: str, title: str) -> str:
        return f"{page_id}_{self.sanitize_filename(title)}.md"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def save_markdown(
        self,
        page_id: str,
        title: str,
        body: str,
        confluence_url: str,
        page_title_map: dict[str, str] | None = None,
    ) -> Optional[Path]:
        """Convert and save a Confluence page as a Markdown file.

        page_title_map: maps page title → local filename or full Confluence URL.
        """
        try:
            markdown_body = self.html_to_markdown(body, page_title_map)

            safe_title_yaml = title.replace('"', '\\"')
            safe_url = confluence_url.replace('"', '\\"')
            filename = self.filename_for(page_id, title)

            frontmatter = (
                f'---\n'
                f'confluence_id: "{page_id}"\n'
                f'confluence_url: "{safe_url}"\n'
                f'title: "{safe_title_yaml}"\n'
                f'extracted_date: "{datetime.now().isoformat()}"\n'
                f'extracted_by: "confluence-poc"\n'
                f'---\n\n'
            )

            file_path = self.export_dir / filename
            file_path.write_text(frontmatter + markdown_body, encoding="utf-8")
            logger.info(f"Exported page {page_id} ({len(frontmatter) + len(markdown_body)} bytes) to {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error exporting page {page_id}: {e}")
            return None
