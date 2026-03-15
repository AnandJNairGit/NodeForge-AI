"""
Web Search Tool.
Searches the web using DuckDuckGo (no API key required) and returns
summarized results for the agent to use as context.
"""
import re
import urllib.request
import urllib.parse
import json
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

DEFAULT_NUM_RESULTS = 5


class WebSearchTool(BaseTool):
    """Searches the web and returns relevant results for Node.js development queries."""

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return (
            "Search the web for information. Useful for looking up npm package documentation, "
            "finding solutions to errors, checking Node.js API references, "
            "and researching best practices. Returns titles, URLs, and snippets."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "query",
                "type": "string",
                "description": "The search query (e.g. 'express middleware authentication', 'mongoose schema validation').",
                "required": True,
            },
            {
                "name": "num_results",
                "type": "integer",
                "description": "Number of results to return. Default is 5, max is 10.",
                "required": False,
                "default": 5,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs["query"]
        num_results = min(kwargs.get("num_results", DEFAULT_NUM_RESULTS), 10)

        try:
            results = self._search_duckduckgo(query, num_results)

            if not results:
                return ToolResult.ok(
                    f"No results found for: '{query}'",
                    match_count=0,
                )

            # Format output
            output_parts = [f"Web search results for: '{query}'\n"]

            for i, result in enumerate(results, 1):
                title = result.get("title", "No title")
                url = result.get("url", "")
                snippet = result.get("snippet", "No description available.")

                output_parts.append(
                    f"--- Result {i} ---\n"
                    f"Title: {title}\n"
                    f"URL: {url}\n"
                    f"Snippet: {snippet}\n"
                )

            output = "\n".join(output_parts)

            return ToolResult.ok(
                output,
                match_count=len(results),
                query=query,
            )

        except Exception as e:
            return ToolResult.fail(f"Web search failed: {str(e)}")

    def _search_duckduckgo(self, query: str, num_results: int) -> List[Dict[str, str]]:
        """
        Search using DuckDuckGo's HTML page and parse results.
        No API key required.
        """
        encoded_query = urllib.parse.quote_plus(query)
        url = f"https://html.duckduckgo.com/html/?q={encoded_query}"

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        }

        req = urllib.request.Request(url, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                html = response.read().decode("utf-8", errors="ignore")
        except Exception as e:
            raise RuntimeError(f"Failed to fetch search results: {str(e)}")

        return self._parse_html_results(html, num_results)

    def _parse_html_results(self, html: str, num_results: int) -> List[Dict[str, str]]:
        """
        Parse DuckDuckGo HTML search results using regex.
        No external HTML parser dependency needed.
        """
        results = []

        # DuckDuckGo HTML results have this structure:
        # <a class="result__a" href="...">title</a>
        # <a class="result__snippet" ...>snippet</a>

        # Find all result blocks
        result_blocks = re.findall(
            r'<a\s+rel="nofollow"\s+class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
            html,
            re.DOTALL,
        )

        snippet_blocks = re.findall(
            r'<a\s+class="result__snippet"[^>]*>(.*?)</a>',
            html,
            re.DOTALL,
        )

        for i, (raw_url, raw_title) in enumerate(result_blocks):
            if i >= num_results:
                break

            # Clean HTML tags from title
            title = re.sub(r"<[^>]+>", "", raw_title).strip()

            # Extract actual URL from DuckDuckGo redirect
            url_match = re.search(r"uddg=([^&]+)", raw_url)
            if url_match:
                actual_url = urllib.parse.unquote(url_match.group(1))
            else:
                actual_url = raw_url

            # Get snippet if available
            snippet = ""
            if i < len(snippet_blocks):
                snippet = re.sub(r"<[^>]+>", "", snippet_blocks[i]).strip()

            if title or actual_url:
                results.append({
                    "title": title,
                    "url": actual_url,
                    "snippet": snippet or "No description available.",
                })

        return results
