"""
Read Webpage Tool.
Fetches a URL and extracts the readable text content from HTML pages.
Useful for reading npm docs, Stack Overflow answers, MDN references, etc.
"""
import re
import urllib.request
import urllib.parse
from typing import Any, Dict, List
from html.parser import HTMLParser

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

# Max content length to return (prevent context overflow)
MAX_CONTENT_CHARS = 15_000

# HTML tags whose content should be skipped
SKIP_TAGS = {
    "script", "style", "nav", "footer", "header", "aside",
    "noscript", "iframe", "svg", "form", "button",
}


class _HTMLTextExtractor(HTMLParser):
    """
    Simple HTML-to-text converter using Python's built-in HTMLParser.
    Strips tags and extracts visible text content.
    """

    def __init__(self):
        super().__init__()
        self._text_parts: List[str] = []
        self._skip_depth = 0
        self._current_tag = ""

    def handle_starttag(self, tag: str, attrs):
        self._current_tag = tag.lower()
        if self._current_tag in SKIP_TAGS:
            self._skip_depth += 1

        # Add line breaks for block elements
        if self._current_tag in {"p", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6",
                                  "li", "tr", "blockquote", "pre", "section", "article"}:
            self._text_parts.append("\n")

        # Format headings
        if self._current_tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(self._current_tag[1])
            self._text_parts.append("#" * level + " ")

        # Format list items
        if self._current_tag == "li":
            self._text_parts.append("• ")

    def handle_endtag(self, tag: str):
        tag = tag.lower()
        if tag in SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

        if tag in {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6",
                    "li", "tr", "blockquote", "pre", "section", "article"}:
            self._text_parts.append("\n")

    def handle_data(self, data: str):
        if self._skip_depth == 0:
            self._text_parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self._text_parts)
        # Collapse excessive whitespace/newlines
        lines = raw.splitlines()
        cleaned = []
        for line in lines:
            stripped = line.strip()
            if stripped:
                cleaned.append(stripped)
        return "\n".join(cleaned)


class ReadWebpageTool(BaseTool):
    """Fetches a URL and returns the readable text content."""

    @property
    def name(self) -> str:
        return "read_webpage"

    @property
    def description(self) -> str:
        return (
            "Fetch a webpage URL and extract its readable text content. "
            "Strips HTML tags, scripts, and navigation elements. "
            "Useful for reading npm package pages, documentation, "
            "Stack Overflow answers, and MDN references."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "url",
                "type": "string",
                "description": "The URL to fetch (e.g. 'https://www.npmjs.com/package/express').",
                "required": True,
            },
            {
                "name": "max_length",
                "type": "integer",
                "description": "Maximum characters of content to return. Default is 15000.",
                "required": False,
                "default": 15000,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        url = kwargs["url"]
        max_length = kwargs.get("max_length", MAX_CONTENT_CHARS)

        # Basic URL validation
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        try:
            parsed = urllib.parse.urlparse(url)
            if not parsed.netloc:
                return ToolResult.fail(f"Invalid URL: {url}")
        except Exception:
            return ToolResult.fail(f"Invalid URL: {url}")

        try:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }

            req = urllib.request.Request(url, headers=headers)

            with urllib.request.urlopen(req, timeout=15) as response:
                content_type = response.headers.get("Content-Type", "")

                # Handle JSON responses (e.g. API endpoints)
                if "application/json" in content_type:
                    raw = response.read().decode("utf-8", errors="ignore")
                    if len(raw) > max_length:
                        raw = raw[:max_length] + "\n... [content truncated]"
                    return ToolResult.ok(
                        f"JSON response from {url}:\n\n{raw}",
                        url=url,
                        content_type="json",
                        content_length=len(raw),
                    )

                # Handle plain text
                if "text/plain" in content_type:
                    raw = response.read().decode("utf-8", errors="ignore")
                    if len(raw) > max_length:
                        raw = raw[:max_length] + "\n... [content truncated]"
                    return ToolResult.ok(
                        f"Content from {url}:\n\n{raw}",
                        url=url,
                        content_type="text",
                        content_length=len(raw),
                    )

                # Handle HTML
                html = response.read().decode("utf-8", errors="ignore")

            # Extract title
            title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.DOTALL | re.IGNORECASE)
            title = re.sub(r"<[^>]+>", "", title_match.group(1)).strip() if title_match else "No title"

            # Extract text from HTML
            extractor = _HTMLTextExtractor()
            extractor.feed(html)
            text = extractor.get_text()

            # Truncate if needed
            truncated = False
            if len(text) > max_length:
                text = text[:max_length] + "\n\n... [content truncated]"
                truncated = True

            if not text.strip():
                return ToolResult.ok(
                    f"Page loaded but no readable text content found: {url}",
                    url=url,
                    title=title,
                )

            output = f"Title: {title}\nURL: {url}\n\n{text}"

            return ToolResult.ok(
                output,
                url=url,
                title=title,
                content_length=len(text),
                truncated=truncated,
            )

        except urllib.error.HTTPError as e:
            return ToolResult.fail(f"HTTP {e.code} error fetching {url}: {e.reason}")
        except urllib.error.URLError as e:
            return ToolResult.fail(f"Failed to connect to {url}: {str(e.reason)}")
        except TimeoutError:
            return ToolResult.fail(f"Request timed out fetching {url}")
        except Exception as e:
            return ToolResult.fail(f"Failed to read webpage: {str(e)}")
